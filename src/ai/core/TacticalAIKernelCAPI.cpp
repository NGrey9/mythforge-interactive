#include "TacticalAIKernelCAPI.h"
#include "TacticalAIKernel.h"

#include <algorithm>
#include <cmath>
#include <cstring>
#include <limits>
#include <new>
#include <string>
#include <type_traits>
#include <unordered_map>
#include <vector>

static_assert(std::is_standard_layout_v<P54AIPlayerStateC>, "P54AIPlayerStateC must be standard layout");
static_assert(std::is_trivially_copyable_v<P54AIPlayerStateC>, "P54AIPlayerStateC must be trivially copyable");
static_assert(std::is_standard_layout_v<P54AIAgentOutC>, "P54AIAgentOutC must be standard layout");
static_assert(std::is_trivially_copyable_v<P54AIAgentOutC>, "P54AIAgentOutC must be trivially copyable");

namespace
{
    using namespace Project54::AI;

    constexpr float kMaxTickDtSec = 0.25f;
    constexpr float kDefaultMaxHealth = 100.0f;
    constexpr float kGrenadeThrowCooldownSec = 12.0f;
    constexpr float kGrenadeMinThrowDistCm = 650.0f;
    constexpr float kGrenadeMaxThrowDistCm = 2100.0f;
    constexpr float kGrenadeFriendlySafetyCm = 480.0f;
    constexpr float kCrouchBlendRatePerSec = 10.0f;

    [[nodiscard]] inline float SanitizeFinite(float V, float Fallback = 0.0f) noexcept
    {
        return std::isfinite(V) ? V : Fallback;
    }

    [[nodiscard]] inline float ClampF(float V, float Lo, float Hi) noexcept
    {
        return std::max(Lo, std::min(V, Hi));
    }

    [[nodiscard]] EFaction ToFaction(int32_t FactionCode) noexcept
    {
        return (FactionCode == P54_AI_FACTION_VIET_MINH)
            ? EFaction::VietMinh_PAVN
            : EFaction::FrenchUnion_CEFEO;
    }

    [[nodiscard]] EArchetype ToArchetype(int32_t ArchetypeCode, EFaction Faction) noexcept
    {
        switch (ArchetypeCode)
        {
        case P54_AI_ARCH_SQ_LEADER:            return EArchetype::SQ_LEADER;
        case P54_AI_ARCH_SQ_SAPPER:            return EArchetype::SQ_SAPPER;
        case P54_AI_ARCH_SQ_SUPPORT:           return EArchetype::SQ_SUPPORT;
        case P54_AI_ARCH_FR_TRENCH_RIFLEMAN:   return EArchetype::FR_01_TrenchRifleman;
        case P54_AI_ARCH_FR_TRENCH_SWEEPER:    return EArchetype::FR_02_TrenchSweeper;
        case P54_AI_ARCH_FR_BUNKER_SUPPRESSOR: return EArchetype::FR_03_BunkerSuppressor;
        case P54_AI_ARCH_FR_GARRISON_NCO:      return EArchetype::FR_04_GarrisonNCO;
        default:
            return (Faction == EFaction::VietMinh_PAVN)
                ? EArchetype::SQ_SUPPORT
                : EArchetype::FR_01_TrenchRifleman;
        }
    }

    [[nodiscard]] EStance ToStance(int32_t StanceCode) noexcept
    {
        switch (StanceCode)
        {
        case P54_AI_STANCE_CROUCHING: return EStance::Crouching;
        case P54_AI_STANCE_PRONE:     return EStance::Prone;
        case P54_AI_STANCE_STANDING:
        default:                      return EStance::Standing;
        }
    }

    [[nodiscard]] ECoverHeightType ToCoverHeightType(int32_t HeightCode) noexcept
    {
        switch (HeightCode)
        {
        case P54_AI_COVER_FIRING_STEP_110CM:    return ECoverHeightType::FiringStep110cm;
        case P54_AI_COVER_HIGH_CORNER:          return ECoverHeightType::HighCorner;
        case P54_AI_COVER_BUNKER_SLIT_130CM:    return ECoverHeightType::BunkerSlit130cm;
        case P54_AI_COVER_HIGH_LANDMARK_BANYAN: return ECoverHeightType::HighLandmarkBanyan;
        case P54_AI_COVER_WINDOW_SILL_110CM:    return ECoverHeightType::WindowSill110cm;
        case P54_AI_COVER_BALCONY_110CM:        return ECoverHeightType::Balcony110cm;
        case P54_AI_COVER_BREACH_CORNER:        return ECoverHeightType::BreachCorner;
        case P54_AI_COVER_LOW_110CM:
        default:                                return ECoverHeightType::Low110cm;
        }
    }

    [[nodiscard]] WeaponAIProfile MakeWeaponFromCode(int32_t WeaponCode)
    {
        switch (WeaponCode)
        {
        case P54_AI_WEAPON_MAS36:       return WeaponAIProfile::MakeMAS36();
        case P54_AI_WEAPON_MAT49:       return WeaponAIProfile::MakeMAT49();
        case P54_AI_WEAPON_PPSH41:      return WeaponAIProfile::MakePPSh41();
        case P54_AI_WEAPON_STEN_MK2:    return WeaponAIProfile::MakeStenMkII();
        case P54_AI_WEAPON_FM2429_LMG:  return WeaponAIProfile::MakeFM2429LMG();
        case P54_AI_WEAPON_RUBY_PISTOL: return WeaponAIProfile::MakeRubyPistol();
        case P54_AI_WEAPON_OF37:        return WeaponAIProfile::MakeOF37();
        case P54_AI_WEAPON_BOM_BA_CANG: return WeaponAIProfile::MakeBomBaCang();
        case P54_AI_WEAPON_MOSIN_M44:
        default:                        return WeaponAIProfile::MakeMosinM44();
        }
    }

    [[nodiscard]] WeaponAIProfile MakeWeaponForArchetype(EArchetype Arch)
    {
        switch (Arch)
        {
        case EArchetype::SQ_LEADER:             return WeaponAIProfile::MakePPSh41();
        case EArchetype::SQ_SAPPER:             return WeaponAIProfile::MakeMAT49();
        case EArchetype::SQ_SUPPORT:            return WeaponAIProfile::MakeMosinM44();
        case EArchetype::FR_01_TrenchRifleman:  return WeaponAIProfile::MakeMAS36();
        case EArchetype::FR_02_TrenchSweeper:   return WeaponAIProfile::MakeMAT49();
        case EArchetype::FR_03_BunkerSuppressor:return WeaponAIProfile::MakeMAT49();
        case EArchetype::FR_04_GarrisonNCO:     return WeaponAIProfile::MakeMAT49();
        }
        return WeaponAIProfile::MakeMAS36();
    }

    [[nodiscard]] int32_t InitialGrenadesForArchetype(EArchetype Arch) noexcept
    {
        switch (Arch)
        {
        case EArchetype::SQ_SAPPER:
        case EArchetype::FR_02_TrenchSweeper:
        case EArchetype::FR_04_GarrisonNCO:
            return 2;
        default:
            return 0;
        }
    }

    [[nodiscard]] float HearingRadiusCmFromLoudnessDb(float LoudnessDb) noexcept
    {
        // Anchored directly to design/gunplay/data/weapons-1954-hill-a1.json
        const float Db = ClampF(SanitizeFinite(LoudnessDb, 150.0f), 60.0f, 195.0f);
        if (Db <= 100.0f) return 1200.0f;
        if (Db <= 148.0f) return 1200.0f + ((Db - 100.0f) / 48.0f) * (6500.0f - 1200.0f);
        if (Db <= 154.0f) return 6500.0f + ((Db - 148.0f) / 6.0f)  * (8500.0f - 6500.0f);
        if (Db <= 164.0f) return 8500.0f + ((Db - 154.0f) / 10.0f) * (12000.0f - 8500.0f);
        if (Db <= 178.0f) return 12000.0f + ((Db - 164.0f) / 14.0f) * (16000.0f - 12000.0f);
        return ClampF(16000.0f + ((Db - 178.0f) / 10.0f) * (22000.0f - 16000.0f), 16000.0f, 22000.0f);
    }

    [[nodiscard]] int32_t MapCalloutToCode(const CalloutEvent& Ev) noexcept
    {
        const std::string& Id = !Ev.AudioLocId.empty() ? Ev.AudioLocId : Ev.TelegraphId;
        if (Id == CalloutIds::FR_Audio_Grenade || Id == CalloutIds::FR_Telegraph_Grenade) return P54_AI_CALLOUT_FR_GRENADE;
        if (Id == CalloutIds::FR_Audio_Reload)      return P54_AI_CALLOUT_FR_RELOAD;
        if (Id == CalloutIds::FR_Audio_FlankLeft)   return P54_AI_CALLOUT_FR_FLANK_LEFT;
        if (Id == CalloutIds::FR_Audio_FlankRight)  return P54_AI_CALLOUT_FR_FLANK_RIGHT;
        if (Id == CalloutIds::FR_Audio_Suppressing) return P54_AI_CALLOUT_FR_SUPPRESSING;
        if (Id == CalloutIds::FR_Audio_Suppressed)  return P54_AI_CALLOUT_FR_SUPPRESSED;
        if (Id == CalloutIds::FR_Audio_BlindFire)   return P54_AI_CALLOUT_FR_BLIND_FIRE;
        if (Id == CalloutIds::FR_HN46_AntiTank)     return P54_AI_CALLOUT_FR_ANTITANK;
        if (Id == CalloutIds::VI_Audio_Grenade || Id == CalloutIds::VI_Telegraph_Grenade) return P54_AI_CALLOUT_VI_GRENADE;
        if (Id == CalloutIds::VI_Audio_Reload)      return P54_AI_CALLOUT_VI_RELOAD;
        if (Id == CalloutIds::VI_Audio_Suppressing) return P54_AI_CALLOUT_VI_SUPPRESSING;
        if (Id == CalloutIds::VI_Audio_Suppressed)  return P54_AI_CALLOUT_VI_SUPPRESSED;
        if (Id == CalloutIds::VI_Audio_FriendlyFire)return P54_AI_CALLOUT_VI_FRIENDLYFIRE;
        return P54_AI_CALLOUT_NONE;
    }

    struct AgentRuntimeMeta
    {
        int32_t NumericId = 0;
        float Health = kDefaultMaxHealth;
        float HitStaggerSec = 0.0f;
        float CrouchAlpha = 0.0f;
        int32_t PeekSide = 0;
        int32_t GrenadesRemaining = 0;
        bool RagdollActive = false;
        bool WantsGrenadeThisTick = false;
        Vec3 RagdollImpulseCmS{0.0f, 0.0f, 0.0f};
        Vec3 AimTargetCm{0.0f, 0.0f, 0.0f};
        int32_t OutOfBandCalloutCode = P54_AI_CALLOUT_NONE;
        int32_t TickCalloutCode = P54_AI_CALLOUT_NONE;
    };

    struct P54AIWorldImpl
    {
        TacticalWorld World;
        // Single shared Blackboard guarantees strict exclusive cover reservation
        // across ALL French Union enemies and Viet Minh allies simultaneously.
        SquadBlackboard SharedBlackboard;

        std::vector<TacticalAgent> EnemySquad;
        std::vector<AgentRuntimeMeta> EnemyMeta;
        std::vector<TacticalAgent> AlliedSquad;
        std::vector<AgentRuntimeMeta> AlliedMeta;

        std::vector<CalloutEvent> PendingCallouts;
        std::unordered_map<std::string, int32_t> CoverIdToInt;

        PlayerMuzzleState LastPlayerState;
        Vec3 LastKnownEnemyThreatPos{900.0f, 0.0f, 70.0f};
        bool HasEnemyThreatPos = false;

        float NowSec = 0.0f;
        std::uint32_t NextGrenadeId = 1;
        int32_t NextAutoCoverId = 1;
        int32_t NextOccluderIndex = 1;
        int32_t NextDoorwayIndex = 1;
        float LastEnemyGrenadeThrowSec = -100.0f;
        float LastAllyGrenadeThrowSec = -100.0f;

        P54AIWorldImpl()
        {
            World.CoverNodes.reserve(64);
            World.Occluders.reserve(96);
            World.LightingZones.reserve(16);
            World.Doorways.reserve(16);
            EnemySquad.reserve(32);
            EnemyMeta.reserve(32);
            AlliedSquad.reserve(16);
            AlliedMeta.reserve(16);
            PendingCallouts.reserve(64);
            CoverIdToInt.reserve(64);
        }

        void ClearAll()
        {
            World.CoverNodes.clear();
            World.Occluders.clear();
            World.LightingZones.clear();
            World.Doorways.clear();
            World.BreachedWallIds.clear();
            SharedBlackboard = SquadBlackboard{};
            EnemySquad.clear();
            EnemyMeta.clear();
            AlliedSquad.clear();
            AlliedMeta.clear();
            PendingCallouts.clear();
            CoverIdToInt.clear();

            LastPlayerState = PlayerMuzzleState{};
            LastKnownEnemyThreatPos = {900.0f, 0.0f, 70.0f};
            HasEnemyThreatPos = false;
            NowSec = 0.0f;
            NextGrenadeId = 1;
            NextAutoCoverId = 1;
            NextOccluderIndex = 1;
            NextDoorwayIndex = 1;
            LastEnemyGrenadeThrowSec = -100.0f;
            LastAllyGrenadeThrowSec = -100.0f;
        }

        [[nodiscard]] bool FindAgentById(
            int32_t AgentId,
            TacticalAgent*& OutAgent,
            AgentRuntimeMeta*& OutMeta) noexcept
        {
            for (std::size_t I = 0; I < EnemyMeta.size(); ++I)
            {
                if (EnemyMeta[I].NumericId == AgentId)
                {
                    OutAgent = &EnemySquad[I];
                    OutMeta = &EnemyMeta[I];
                    return true;
                }
            }
            for (std::size_t I = 0; I < AlliedMeta.size(); ++I)
            {
                if (AlliedMeta[I].NumericId == AgentId)
                {
                    OutAgent = &AlliedSquad[I];
                    OutMeta = &AlliedMeta[I];
                    return true;
                }
            }
            OutAgent = nullptr;
            OutMeta = nullptr;
            return false;
        }

        [[nodiscard]] int32_t LookupReservedCoverInt(const std::string& CoverIdStr) const noexcept
        {
            if (CoverIdStr.empty())
            {
                return -1;
            }
            const auto It = CoverIdToInt.find(CoverIdStr);
            if (It != CoverIdToInt.end())
            {
                return It->second;
            }
            return -1;
        }

        void AddLowCoverOccluderInFrontOfNode(const CoverNode& Node, float HalfWidthCm, float DepthCm, float HeightCm, const char* RoleStr, const char* MatTag)
        {
            const Vec3 Fwd = Vec3::FromYawDeg(Node.FacingDeg);
            const Vec3 Center = {
                Node.Pos.X + Fwd.X * 55.0f,
                Node.Pos.Y + Fwd.Y * 55.0f,
                Node.Pos.Z
            };
            // Axis-aligned footprint conservatively oriented to cover facing
            const float CosA = std::fabs(Fwd.X);
            const float SinA = std::fabs(Fwd.Y);
            const float HalfX = 0.5f * DepthCm * CosA + HalfWidthCm * SinA;
            const float HalfY = 0.5f * DepthCm * SinA + HalfWidthCm * CosA;

            OccluderBox Box;
            Box.Id = "SHOT1_OCC_" + std::to_string(NextOccluderIndex++);
            Box.Min = {Center.X - HalfX, Center.Y - HalfY, Center.Z};
            Box.Max = {Center.X + HalfX, Center.Y + HalfY, Center.Z + HeightCm};
            Box.Role = RoleStr;
            Box.MaterialTag = MatTag;
            Box.Act = Node.Act;
            Box.BlocksVision = true;
            Box.BlocksBullets = true;
            World.Occluders.push_back(std::move(Box));
        }

        int32_t RegisterCoverInternal(
            int32_t CoverId,
            float XCm,
            float YCm,
            float ZCm,
            float FacingDeg,
            int32_t HeightType,
            int32_t CanLeanLeft,
            int32_t CanLeanRight,
            int32_t Act)
        {
            int32_t AssignedId = CoverId;
            if (AssignedId <= 0)
            {
                AssignedId = NextAutoCoverId++;
            }
            else if (AssignedId >= NextAutoCoverId)
            {
                NextAutoCoverId = AssignedId + 1;
            }

            std::string StrId = "COV_" + std::to_string(AssignedId);
            if (CoverIdToInt.find(StrId) != CoverIdToInt.end())
            {
                // Update existing node in place if same numeric ID re-registered
                for (CoverNode& Existing : World.CoverNodes)
                {
                    if (Existing.Id == StrId)
                    {
                        Existing.Pos = {SanitizeFinite(XCm), SanitizeFinite(YCm), SanitizeFinite(ZCm)};
                        Existing.FacingDeg = SanitizeFinite(FacingDeg);
                        Existing.HeightType = ToCoverHeightType(HeightType);
                        Existing.CanLeanLeft = (CanLeanLeft != 0);
                        Existing.CanLeanRight = (CanLeanRight != 0);
                        Existing.Act = std::max(1, Act);
                        return AssignedId;
                    }
                }
            }

            CoverNode Node;
            Node.Id = StrId;
            Node.Pos = {SanitizeFinite(XCm), SanitizeFinite(YCm), SanitizeFinite(ZCm)};
            Node.FacingDeg = SanitizeFinite(FacingDeg);
            Node.HeightType = ToCoverHeightType(HeightType);
            Node.CanLeanLeft = (CanLeanLeft != 0);
            Node.CanLeanRight = (CanLeanRight != 0);
            Node.Act = std::max(1, Act);
            Node.ZoneId = (Node.Pos.X < 0.0f) ? "LZ_Shot1_BunkerInterior" : "LZ_Shot1_DawnSlope";
            Node.Sector = "HillA1_Shot1";

            World.CoverNodes.push_back(std::move(Node));
            CoverIdToInt.emplace(std::move(StrId), AssignedId);
            return AssignedId;
        }
    };

    void UpdatePeekAndCrouch(
        const TacticalAgent& Agent,
        AgentRuntimeMeta& Meta,
        const TacticalWorld& World,
        float DtSec) noexcept
    {
        if (!Agent.IsAlive)
        {
            Meta.PeekSide = 0;
            Meta.CrouchAlpha = 1.0f;
            return;
        }

        float TargetCrouch = 0.0f;
        if (Agent.Stance == EStance::Crouching || Agent.Stance == EStance::Prone)
        {
            TargetCrouch = 1.0f;
        }
        else if (Agent.State == EAgentState::InCoverPeeking &&
                 !Agent.FiredShotThisTick &&
                 Agent.FireCooldownSec > 0.45f)
        {
            // Subtle between-shot tactical dip behind 110cm low cover
            TargetCrouch = 0.55f;
        }

        const float Blend = ClampF(DtSec * kCrouchBlendRatePerSec, 0.0f, 1.0f);
        Meta.CrouchAlpha += (TargetCrouch - Meta.CrouchAlpha) * Blend;
        Meta.CrouchAlpha = ClampF(Meta.CrouchAlpha, 0.0f, 1.0f);

        // Compute cover lean/peek side (-1, 0, +1)
        const bool IsActiveCoverFire =
            (Agent.State == EAgentState::InCoverPeeking || Agent.State == EAgentState::SuppressingLKP) &&
            !Agent.IsPinned() &&
            Meta.HitStaggerSec <= 0.0f &&
            !Agent.ReservedCoverId.empty();

        if (!IsActiveCoverFire)
        {
            Meta.PeekSide = 0;
            return;
        }

        const CoverNode* Node = World.FindCoverById(Agent.ReservedCoverId);
        if (Node == nullptr)
        {
            Meta.PeekSide = 0;
            return;
        }

        if (Node->CanLeanLeft && !Node->CanLeanRight)
        {
            Meta.PeekSide = -1;
        }
        else if (!Node->CanLeanLeft && Node->CanLeanRight)
        {
            Meta.PeekSide = +1;
        }
        else if (Node->CanLeanLeft && Node->CanLeanRight)
        {
            const Vec3 CoverFwd = Vec3::FromYawDeg(Node->FacingDeg);
            const Vec3 CoverRight = {-CoverFwd.Y, CoverFwd.X, 0.0f};
            const Vec3 ToAim = Meta.AimTargetCm - Node->Pos;
            const float Lateral = Vec3::Dot2D(ToAim, CoverRight);
            Meta.PeekSide = (Lateral >= 0.0f) ? +1 : -1;
        }
        else
        {
            Meta.PeekSide = 0;
        }
    }

    [[nodiscard]] bool IsAnySquadmateNearPoint(
        const std::vector<TacticalAgent>& Squad,
        const Vec3& TargetPos,
        float MinSafeRadiusCm) noexcept
    {
        for (const TacticalAgent& Other : Squad)
        {
            if (Other.IsAlive && Vec3::Dist2D(Other.Pos, TargetPos) < MinSafeRadiusCm)
            {
                return true;
            }
        }
        return false;
    }

    void FillAgentOutput(
        const TacticalAgent& Agent,
        const AgentRuntimeMeta& Meta,
        const P54AIWorldImpl& Impl,
        P54AIAgentOutC& Out) noexcept
    {
        std::memset(&Out, 0, sizeof(Out));

        Out.agent_id = Meta.NumericId;
        Out.faction = static_cast<int32_t>(Agent.Faction);
        Out.archetype = static_cast<int32_t>(Agent.Archetype);
        Out.role_enum = static_cast<int32_t>(Agent.Role);
        Out.state_enum = static_cast<int32_t>(Agent.State);
        Out.stance_enum = static_cast<int32_t>(Agent.Stance);

        Out.pos_cm[0] = Agent.Pos.X;
        Out.pos_cm[1] = Agent.Pos.Y;
        Out.pos_cm[2] = Agent.Pos.Z;

        const Vec3 MoveTarget = Agent.HasMoveGoal ? Agent.MoveGoalPos : Agent.Pos;
        Out.move_target_cm[0] = MoveTarget.X;
        Out.move_target_cm[1] = MoveTarget.Y;
        Out.move_target_cm[2] = MoveTarget.Z;

        Out.aim_target_cm[0] = Meta.AimTargetCm.X;
        Out.aim_target_cm[1] = Meta.AimTargetCm.Y;
        Out.aim_target_cm[2] = Meta.AimTargetCm.Z;

        Out.yaw_deg = WrapAngleDeg(Agent.FacingDeg);
        Out.crouch_alpha = Meta.CrouchAlpha;
        Out.peek_side = Meta.PeekSide;
        Out.suppression_0_100 = Agent.Suppression;
        Out.health = Meta.Health;
        Out.alive = Agent.IsAlive ? 1 : 0;
        Out.has_direct_los = (Agent.IsAlive && Agent.Memory.HasDirectLOS) ? 1 : 0;

        const bool CanFire = Agent.IsAlive && (Meta.HitStaggerSec <= 0.0f) && Agent.FiredShotThisTick;
        Out.wants_fire = CanFire ? 1 : 0;
        Out.fire_spread_deg = CanFire
            ? Agent.LastShotSpreadDeg
            : HumanizedPerception::ComputeAimSpreadDeg(Agent, Impl.NowSec);

        Out.wants_reload = (Agent.IsAlive && Agent.ReloadRemainingSec > 0.0f) ? 1 : 0;
        Out.wants_grenade = (Agent.IsAlive && Meta.WantsGrenadeThisTick) ? 1 : 0;
        Out.hit_stagger_sec = Meta.HitStaggerSec;
        Out.ragdoll_active = Meta.RagdollActive ? 1 : 0;

        Out.ragdoll_impulse_cm_s[0] = Meta.RagdollImpulseCmS.X;
        Out.ragdoll_impulse_cm_s[1] = Meta.RagdollImpulseCmS.Y;
        Out.ragdoll_impulse_cm_s[2] = Meta.RagdollImpulseCmS.Z;

        Out.callout_code = Meta.TickCalloutCode;
        Out.reserved_cover_id = Agent.IsAlive
            ? Impl.LookupReservedCoverInt(Agent.ReservedCoverId)
            : -1;
    }

} // namespace

extern "C" {

P54_AI_API void* p54_ai_create_world(void)
{
    return static_cast<void*>(new (std::nothrow) P54AIWorldImpl());
}

P54_AI_API void p54_ai_destroy_world(void* world)
{
    if (world == nullptr)
    {
        return;
    }
    delete static_cast<P54AIWorldImpl*>(world);
}

P54_AI_API void p54_ai_reset_hill_a1_shot1(void* world)
{
    if (world == nullptr)
    {
        return;
    }
    auto* Impl = static_cast<P54AIWorldImpl*>(world);
    Impl->ClearAll();

    // =========================================================================
    // Phase 3A Hill A1 Shot 1 Diorama (15m x 15m+ Bunker -> Dawn Crest Slope)
    // =========================================================================
    // Aligned 1:1 with Godot Hill A1 Shot 1 scene via CoordinateAdapter:
    //   Player spawns inside bunker at AI (-260, 0, 0) cm [Godot (0, 0, +2.6m)]
    //   Bunker concrete exit wall sits at X = [-40, 0] cm with 120 cm doorway
    //   at Y in [-60, +60] cm; exterior red-clay slope rises +X -> +1650 cm.
    // =========================================================================

    // 1. Lighting Zones (EV100 Dark Bunker -> Dawn Threshold -> Bright Exterior)
    Impl->World.LightingZones.push_back(LightingZone{
        "LZ_Shot1_BunkerInterior",
        {-650.0f, -600.0f, -50.0f},
        {-10.0f,   600.0f, 320.0f},
        -2.0f,
        true,
        4
    });
    Impl->World.LightingZones.push_back(LightingZone{
        "LZ_Shot1_DawnThreshold",
        {-10.0f, -220.0f, -50.0f},
        {180.0f,  220.0f, 320.0f},
        -1.8f,
        false,
        4
    });
    Impl->World.LightingZones.push_back(LightingZone{
        "LZ_Shot1_DawnSlope",
        {180.0f, -1200.0f, -50.0f},
        {2200.0f, 1200.0f, 650.0f},
        5.0f,
        false,
        4
    });

    // 2. Concrete Bunker Entrance Walls (120 cm doorway gap at Y in [-60, +60])
    Impl->World.Occluders.push_back(OccluderBox{
        "SHOT1_Bunker_FrontL",
        {-40.0f, -580.0f, 0.0f},
        {  0.0f,  -60.0f, 260.0f},
        "high_cover_brick",
        "Brick_Masonry",
        4,
        true, true, false, false, false
    });
    Impl->World.Occluders.push_back(OccluderBox{
        "SHOT1_Bunker_FrontR",
        {-40.0f,   60.0f, 0.0f},
        {  0.0f,  580.0f, 260.0f},
        "high_cover_brick",
        "Brick_Masonry",
        4,
        true, true, false, false, false
    });
    Impl->World.Occluders.push_back(OccluderBox{
        "SHOT1_Bunker_SideL",
        {-580.0f, -580.0f, 0.0f},
        { -40.0f, -540.0f, 260.0f},
        "high_cover_brick",
        "Brick_Masonry",
        4,
        true, true, false, false, false
    });
    Impl->World.Occluders.push_back(OccluderBox{
        "SHOT1_Bunker_SideR",
        {-580.0f,  540.0f, 0.0f},
        { -40.0f,  580.0f, 260.0f},
        "high_cover_brick",
        "Brick_Masonry",
        4,
        true, true, false, false, false
    });

    // Auto-detect the 120 cm bunker exit doorway at (-20, 0, 0) for allied anti-jam!
    Impl->World.AutoDetectDoorwaysFromOccluders();

    // 3. Cover Graph (16 Exclusive Tactical Cover Nodes: COV_1 .. COV_16)
    struct Shot1CoverSpec
    {
        int32_t Id;
        float X, Y, Z;
        float FacingDeg;
        int32_t HeightType;
        int32_t LeanL, LeanR;
        float OccHalfW, OccDepth, OccHeight;
        const char* OccRole;
        const char* OccMat;
    };

    static constexpr Shot1CoverSpec kShot1Covers[] = {
        // Allied Bunker Interior & Exterior Apron Flanks (> 280 cm clear of doorway)
        { 1, -200.0f, -240.0f,   0.0f,    0.0f, P54_AI_COVER_LOW_110CM,            1, 1, 80.0f, 45.0f, 110.0f, "low_cover_sandbag",   "Sandbag_Wet" },
        { 2, -200.0f,  240.0f,   0.0f,    0.0f, P54_AI_COVER_LOW_110CM,            1, 1, 80.0f, 45.0f, 110.0f, "low_cover_sandbag",   "Sandbag_Wet" },
        { 3,  220.0f, -280.0f,  10.0f,   15.0f, P54_AI_COVER_LOW_110CM,            1, 1, 85.0f, 50.0f, 110.0f, "low_cover_mud_mound", "Clay_Mud"    },
        { 4,  220.0f,  280.0f,  10.0f,  -15.0f, P54_AI_COVER_LOW_110CM,            1, 1, 85.0f, 50.0f, 110.0f, "low_cover_sandbag",   "Sandbag_Wet" },

        // Mid-Slope Assault Sandbags (Ally forward bounds)
        { 5,  460.0f, -340.0f,  25.0f,   18.0f, P54_AI_COVER_LOW_110CM,            1, 1, 90.0f, 50.0f, 110.0f, "low_cover_mud_mound", "Clay_Mud"    },
        { 6,  480.0f,  320.0f,  25.0f,  -18.0f, P54_AI_COVER_LOW_110CM,            1, 1, 90.0f, 50.0f, 110.0f, "low_cover_sandbag",   "Sandbag_Wet" },

        // Wide Lateral Shell-Crater Berms (Flanker >= 45 deg angle nodes!)
        { 7,  460.0f, -580.0f,  35.0f,  130.0f, P54_AI_COVER_LOW_110CM,            1, 1, 95.0f, 55.0f, 110.0f, "low_cover_mud_mound", "Clay_Mud"    },
        { 8,  460.0f,  580.0f,  35.0f, -130.0f, P54_AI_COVER_LOW_110CM,            1, 1, 95.0f, 55.0f, 110.0f, "low_cover_mud_mound", "Clay_Mud"    },

        // French Forward Defense Parapets (Aligned to Shot 1 sandbag & Banyan landmarks)
        { 9,  780.0f, -240.0f,  60.0f,  165.0f, P54_AI_COVER_LOW_110CM,            1, 1, 95.0f, 50.0f, 110.0f, "low_cover_sandbag",   "Sandbag_Wet" },
        {10,  920.0f,  245.0f,  75.0f, -165.0f, P54_AI_COVER_LOW_110CM,            1, 1, 95.0f, 50.0f, 110.0f, "low_cover_sandbag",   "Sandbag_Wet" },
        {11,  860.0f, -520.0f,  70.0f,  145.0f, P54_AI_COVER_HIGH_LANDMARK_BANYAN, 1, 1, 65.0f, 65.0f, 112.0f, "low_cover_mud_mound", "Wood_Thick"  },
        {12,  940.0f,  540.0f,  80.0f, -145.0f, P54_AI_COVER_LOW_110CM,            1, 1, 90.0f, 50.0f, 110.0f, "low_cover_sandbag",   "Sandbag_Wet" },

        // Dawn Crest Suppression Line & Embrasures (Suppressor primary anchors)
        {13, 1080.0f,  -85.0f,  90.0f,  180.0f, P54_AI_COVER_BUNKER_SLIT_130CM,    0, 0, 95.0f, 50.0f, 112.0f, "low_cover_sandbag",   "Sandbag_Wet" },
        {14, 1140.0f,  165.0f,  95.0f, -172.0f, P54_AI_COVER_LOW_110CM,            1, 1, 95.0f, 50.0f, 110.0f, "low_cover_sandbag",   "Sandbag_Wet" },

        // Rear Crest Fallback Cover (>= 680 cm escape nodes for OF-37 grenade scatter)
        {15, 1520.0f, -360.0f, 120.0f,  165.0f, P54_AI_COVER_LOW_110CM,            1, 1, 95.0f, 50.0f, 110.0f, "low_cover_sandbag",   "Sandbag_Wet" },
        {16, 1640.0f,  380.0f, 125.0f, -165.0f, P54_AI_COVER_LOW_110CM,            1, 1, 95.0f, 50.0f, 110.0f, "low_cover_sandbag",   "Sandbag_Wet" }
    };

    for (const Shot1CoverSpec& Spec : kShot1Covers)
    {
        Impl->RegisterCoverInternal(
            Spec.Id, Spec.X, Spec.Y, Spec.Z,
            Spec.FacingDeg, Spec.HeightType, Spec.LeanL, Spec.LeanR, 4);
        Impl->AddLowCoverOccluderInFrontOfNode(
            Impl->World.CoverNodes.back(),
            Spec.OccHalfW, Spec.OccDepth, Spec.OccHeight,
            Spec.OccRole, Spec.OccMat);
    }
}

P54_AI_API int32_t p54_ai_register_cover_node(
    void* world,
    int32_t cover_id,
    float x_cm,
    float y_cm,
    float z_cm,
    float facing_deg,
    int32_t height_type,
    int32_t can_lean_left,
    int32_t can_lean_right,
    int32_t act)
{
    if (world == nullptr)
    {
        return -1;
    }
    auto* Impl = static_cast<P54AIWorldImpl*>(world);
    return Impl->RegisterCoverInternal(
        cover_id, x_cm, y_cm, z_cm, facing_deg,
        height_type, can_lean_left, can_lean_right, act);
}

P54_AI_API int32_t p54_ai_register_occluder_box(
    void* world,
    float min_x_cm,
    float min_y_cm,
    float min_z_cm,
    float max_x_cm,
    float max_y_cm,
    float max_z_cm,
    int32_t blocks_vision,
    int32_t blocks_bullets,
    int32_t is_high_wall,
    int32_t act)
{
    if (world == nullptr)
    {
        return 0;
    }
    auto* Impl = static_cast<P54AIWorldImpl*>(world);
    OccluderBox Box;
    Box.Id = "CUSTOM_OCC_" + std::to_string(Impl->NextOccluderIndex++);
    Box.Min = {
        std::min(SanitizeFinite(min_x_cm), SanitizeFinite(max_x_cm)),
        std::min(SanitizeFinite(min_y_cm), SanitizeFinite(max_y_cm)),
        std::min(SanitizeFinite(min_z_cm), SanitizeFinite(max_z_cm))
    };
    Box.Max = {
        std::max(SanitizeFinite(min_x_cm), SanitizeFinite(max_x_cm)),
        std::max(SanitizeFinite(min_y_cm), SanitizeFinite(max_y_cm)),
        std::max(SanitizeFinite(min_z_cm), SanitizeFinite(max_z_cm))
    };
    Box.Role = (is_high_wall != 0) ? "high_cover_brick" : "low_cover_sandbag";
    Box.MaterialTag = (is_high_wall != 0) ? "Brick_Masonry" : "Sandbag_Wet";
    Box.Act = std::max(1, act);
    Box.BlocksVision = (blocks_vision != 0);
    Box.BlocksBullets = (blocks_bullets != 0);
    Impl->World.Occluders.push_back(std::move(Box));
    return 1;
}

P54_AI_API int32_t p54_ai_register_doorway(
    void* world,
    float center_x_cm,
    float center_y_cm,
    float center_z_cm,
    float normal_x,
    float normal_y,
    float width_cm,
    float height_cm,
    int32_t act)
{
    if (world == nullptr)
    {
        return 0;
    }
    auto* Impl = static_cast<P54AIWorldImpl*>(world);
    DoorwayPortal Door;
    Door.Id = "CUSTOM_DOOR_" + std::to_string(Impl->NextDoorwayIndex++);
    Door.Center = {SanitizeFinite(center_x_cm), SanitizeFinite(center_y_cm), SanitizeFinite(center_z_cm)};
    Door.Normal2D = Vec3{SanitizeFinite(normal_x, 1.0f), SanitizeFinite(normal_y, 0.0f), 0.0f}.Normalized2D();
    Door.WidthCm = ClampF(SanitizeFinite(width_cm, 120.0f), 80.0f, 300.0f);
    Door.HeightCm = ClampF(SanitizeFinite(height_cm, 230.0f), 160.0f, 350.0f);
    Door.Act = std::max(1, act);
    Impl->World.Doorways.push_back(std::move(Door));
    return 1;
}

P54_AI_API int32_t p54_ai_spawn_agent(
    void* world,
    int32_t agent_id,
    int32_t faction,
    int32_t archetype,
    float x_cm,
    float y_cm,
    float z_cm)
{
    if (world == nullptr)
    {
        return 0;
    }
    auto* Impl = static_cast<P54AIWorldImpl*>(world);

    // Reject duplicate numeric IDs
    TacticalAgent* ExistingAgent = nullptr;
    AgentRuntimeMeta* ExistingMeta = nullptr;
    if (Impl->FindAgentById(agent_id, ExistingAgent, ExistingMeta))
    {
        return 0;
    }

    const EFaction Fac = ToFaction(faction);
    const EArchetype Arch = ToArchetype(archetype, Fac);
    const WeaponAIProfile Weapon = MakeWeaponForArchetype(Arch);

    TacticalAgent Agent;
    Agent.AgentId = ((Fac == EFaction::VietMinh_PAVN) ? "ALLY_" : "FR_") + std::to_string(agent_id);
    Agent.Faction = Fac;
    Agent.Archetype = Arch;
    Agent.Weapon = Weapon;
    Agent.Pos = {SanitizeFinite(x_cm), SanitizeFinite(y_cm), SanitizeFinite(z_cm)};
    Agent.FacingDeg = (Fac == EFaction::VietMinh_PAVN) ? 0.0f : 180.0f;
    Agent.Stance = EStance::Standing;
    Agent.IsAlive = true;
    Agent.AmmoInMag = Weapon.MagCapacity;
    Agent.LastShotSpreadDeg = TacticalAIConstants::InitialAcquisitionSpreadDeg;

    AgentRuntimeMeta Meta;
    Meta.NumericId = agent_id;
    Meta.Health = kDefaultMaxHealth;
    Meta.GrenadesRemaining = InitialGrenadesForArchetype(Arch);
    const Vec3 LookDir = Vec3::FromYawDeg(Agent.FacingDeg);
    Meta.AimTargetCm = Agent.Pos + LookDir * 500.0f + Vec3{0.0f, 0.0f, 140.0f};

    if (Fac == EFaction::VietMinh_PAVN)
    {
        Agent.Role = (Arch == EArchetype::SQ_LEADER) ? ESquadRole::PointEscort : ESquadRole::Overwatch;
        Impl->AlliedSquad.push_back(std::move(Agent));
        Impl->AlliedMeta.push_back(Meta);
    }
    else
    {
        Impl->EnemySquad.push_back(std::move(Agent));
        Impl->EnemyMeta.push_back(Meta);
    }
    return 1;
}

P54_AI_API void p54_ai_notify_sound(
    void* world,
    float x_cm,
    float y_cm,
    float z_cm,
    float loudness_db,
    int32_t source_faction)
{
    if (world == nullptr)
    {
        return;
    }
    auto* Impl = static_cast<P54AIWorldImpl*>(world);
    const Vec3 SoundPos{SanitizeFinite(x_cm), SanitizeFinite(y_cm), SanitizeFinite(z_cm)};

    WeaponAIProfile SoundProfile = WeaponAIProfile::MakeMosinM44();
    SoundProfile.LoudnessDb = SanitizeFinite(loudness_db, 155.0f);
    SoundProfile.AIHearingRadiusCm = HearingRadiusCmFromLoudnessDb(SoundProfile.LoudnessDb);

    // Notify French Union defenders of player/ally/neutral combat noise
    if (source_faction != P54_AI_FACTION_FRENCH_UNION)
    {
        for (TacticalAgent& Enemy : Impl->EnemySquad)
        {
            if (!Enemy.IsAlive)
            {
                continue;
            }
            HumanizedPerception::ProcessWeaponFiredStimulus(
                Enemy, SoundProfile, SoundPos, Impl->World, Impl->NowSec);
        }
    }

    // Notify Viet Minh allies of French gunfire/explosions
    if (source_faction != P54_AI_FACTION_VIET_MINH)
    {
        Impl->LastKnownEnemyThreatPos = SoundPos;
        Impl->HasEnemyThreatPos = true;
        for (TacticalAgent& Ally : Impl->AlliedSquad)
        {
            if (!Ally.IsAlive)
            {
                continue;
            }
            if (Vec3::Dist(Ally.Pos, SoundPos) <= SoundProfile.AIHearingRadiusCm)
            {
                HumanizedPerception::ProcessWeaponFiredStimulus(
                    Ally, SoundProfile, SoundPos, Impl->World, Impl->NowSec);
            }
        }
    }
}

P54_AI_API void p54_ai_notify_bullet_whiz(
    void* world,
    int32_t agent_id,
    float closest_dist_cm)
{
    if (world == nullptr)
    {
        return;
    }
    auto* Impl = static_cast<P54AIWorldImpl*>(world);
    TacticalAgent* Agent = nullptr;
    AgentRuntimeMeta* Meta = nullptr;
    if (!Impl->FindAgentById(agent_id, Agent, Meta) || !Agent->IsAlive)
    {
        return;
    }

    WeaponAIProfile WhizProfile = WeaponAIProfile::MakePPSh41();
    WhizProfile.WhizRadiusAICm = TacticalAIConstants::BulletWhizRadiusCm;
    WhizProfile.NearMissSuppressionImpulse = TacticalAIConstants::DefaultNearMissSuppression;

    const std::size_t PrevCalloutCount = Impl->PendingCallouts.size();
    SquadTacticsCoordinator::ApplyBulletNearMissSuppression(
        *Agent,
        WhizProfile,
        SanitizeFinite(closest_dist_cm, 9999.0f),
        Impl->NowSec,
        Impl->SharedBlackboard,
        Impl->PendingCallouts);

    if (Impl->PendingCallouts.size() > PrevCalloutCount)
    {
        Meta->OutOfBandCalloutCode = MapCalloutToCode(Impl->PendingCallouts.back());
    }
}

P54_AI_API void p54_ai_notify_grenade(
    void* world,
    float x_cm,
    float y_cm,
    float z_cm,
    float fuse_sec)
{
    if (world == nullptr)
    {
        return;
    }
    auto* Impl = static_cast<P54AIWorldImpl*>(world);

    ActiveGrenadeThreat Grenade;
    Grenade.GrenadeId = Impl->NextGrenadeId++;
    Grenade.Origin = {SanitizeFinite(x_cm), SanitizeFinite(y_cm), SanitizeFinite(z_cm)};
    Grenade.ThrowerFaction = EFaction::VietMinh_PAVN;
    Grenade.LandedTimeSec = Impl->NowSec;
    Grenade.FuseRemainingSec = std::max(0.05f, SanitizeFinite(fuse_sec, 3.5f));
    Grenade.LethalRadiusCm = TacticalAIConstants::GrenadeLethalRadiusCm;
    Grenade.ScatterRadiusCm = TacticalAIConstants::GrenadeDetectRadiusCm;
    Grenade.IsBomBaCang = false;
    Grenade.Detonated = false;

    Impl->SharedBlackboard.RegisterGrenade(Grenade);

    // Stamp exact landing perception timestamp for agents currently inside 600 cm scatter radius
    // so human 0.35s reaction delay completes deterministically within <= 0.40s at 20Hz or 60Hz.
    auto StampPerception = [&](std::vector<TacticalAgent>& Squad)
    {
        for (TacticalAgent& Agent : Squad)
        {
            if (!Agent.IsAlive)
            {
                continue;
            }
            if (Vec3::Dist(Agent.Pos, Grenade.Origin) <= Grenade.ScatterRadiusCm &&
                !Agent.GrenadeReaction.EvasionActive)
            {
                Agent.GrenadeReaction.ActiveGrenadeId = Grenade.GrenadeId;
                Agent.GrenadeReaction.FirstPerceivedTimeSec = Impl->NowSec;
                Agent.GrenadeReaction.TelegraphEmitted = false;
                Agent.GrenadeReaction.EvasionActive = false;
            }
        }
    };
    StampPerception(Impl->EnemySquad);
    StampPerception(Impl->AlliedSquad);
}

P54_AI_API int32_t p54_ai_apply_damage(
    void* world,
    int32_t agent_id,
    float damage,
    int32_t hit_zone,
    float impulse_x,
    float impulse_y,
    float impulse_z)
{
    if (world == nullptr)
    {
        return 0;
    }
    auto* Impl = static_cast<P54AIWorldImpl*>(world);
    TacticalAgent* Agent = nullptr;
    AgentRuntimeMeta* Meta = nullptr;
    if (!Impl->FindAgentById(agent_id, Agent, Meta) || !Agent->IsAlive)
    {
        return 0;
    }

    const float CleanDamage = std::max(0.0f, SanitizeFinite(damage, 0.0f));
    if (CleanDamage <= 0.0f)
    {
        return 0;
    }

    Meta->Health = std::max(0.0f, Meta->Health - CleanDamage);
    Meta->RagdollImpulseCmS = {
        SanitizeFinite(impulse_x),
        SanitizeFinite(impulse_y),
        SanitizeFinite(impulse_z)
    };

    float StaggerDurSec = 0.35f;
    float SuppressionShock = 30.0f;
    if (hit_zone == P54_AI_HITZONE_HEAD)
    {
        StaggerDurSec = 0.55f;
        SuppressionShock = 50.0f;
    }
    else if (hit_zone == P54_AI_HITZONE_TORSO)
    {
        StaggerDurSec = 0.42f;
        SuppressionShock = 35.0f;
    }
    else
    {
        StaggerDurSec = 0.28f;
        SuppressionShock = 20.0f;
    }

    if (Meta->Health <= 0.0f)
    {
        Meta->Health = 0.0f;
        Meta->HitStaggerSec = 0.0f;
        Meta->RagdollActive = true;
        Agent->IsAlive = false;
        Agent->FiredShotThisTick = false;
        Agent->HasMoveGoal = false;
        Agent->Velocity = {0.0f, 0.0f, 0.0f};
        Impl->SharedBlackboard.ReleaseCoverForAgent(Agent->AgentId);
        Agent->ReservedCoverId.clear();
        return 2; // Lethal kill -> ragdoll triggered
    }

    Meta->HitStaggerSec = std::max(Meta->HitStaggerSec, StaggerDurSec);
    Agent->Suppression = ClampF(Agent->Suppression + SuppressionShock, 0.0f, 100.0f);
    return 1; // Non-lethal hit -> stagger applied
}

P54_AI_API int32_t p54_ai_tick(
    void* world,
    float dt_sec,
    const P54AIPlayerStateC* player_state,
    P54AIAgentOutC* out_agents,
    int32_t max_agents)
{
    if (world == nullptr)
    {
        return 0;
    }
    auto* Impl = static_cast<P54AIWorldImpl*>(world);

    const float CleanDt = ClampF(SanitizeFinite(dt_sec, 0.0f), 0.0f, kMaxTickDtSec);
    Impl->NowSec += CleanDt;

    // 1. Update Player Muzzle & Kinematics State
    int32_t ActiveAct = 0;
    if (player_state != nullptr)
    {
        Impl->LastPlayerState.Position = {
            SanitizeFinite(player_state->pos_cm[0]),
            SanitizeFinite(player_state->pos_cm[1]),
            SanitizeFinite(player_state->pos_cm[2])
        };
        Vec3 AimFwd{
            SanitizeFinite(player_state->aim_forward_cm[0], 1.0f),
            SanitizeFinite(player_state->aim_forward_cm[1], 0.0f),
            0.0f
        };
        if (AimFwd.Length2DSq() < 1e-6f)
        {
            AimFwd = {1.0f, 0.0f, 0.0f};
        }
        Impl->LastPlayerState.AimForward2D = AimFwd.Normalized2D();
        Impl->LastPlayerState.Velocity = {
            SanitizeFinite(player_state->velocity_cm_s[0]),
            SanitizeFinite(player_state->velocity_cm_s[1]),
            SanitizeFinite(player_state->velocity_cm_s[2])
        };
        Impl->LastPlayerState.Stance = ToStance(player_state->stance);
        Impl->LastPlayerState.IsFiringThisTick = (player_state->is_firing != 0);
        Impl->LastPlayerState.ActiveWeapon = MakeWeaponFromCode(player_state->active_weapon_code);
        ActiveAct = std::max(0, player_state->active_act);
    }

    // 2. Determine Primary Enemy Threat Position for Allied Overwatch
    Vec3 PrimaryEnemyThreat = Impl->LastPlayerState.Position + Impl->LastPlayerState.AimForward2D * 1000.0f;
    float NearestEnemyDistSq = std::numeric_limits<float>::infinity();
    bool FoundAliveEnemy = false;
    for (const TacticalAgent& Enemy : Impl->EnemySquad)
    {
        if (!Enemy.IsAlive)
        {
            continue;
        }
        const float D2 = (Enemy.Pos - Impl->LastPlayerState.Position).LengthSq();
        if (D2 < NearestEnemyDistSq)
        {
            NearestEnemyDistSq = D2;
            PrimaryEnemyThreat = Enemy.Pos;
            FoundAliveEnemy = true;
        }
    }
    if (!FoundAliveEnemy && Impl->HasEnemyThreatPos)
    {
        PrimaryEnemyThreat = Impl->LastKnownEnemyThreatPos;
    }

    // 3. Reset Per-Tick Callout / Grenade Buffers (Preserves Pre-Reserved Capacity)
    Impl->PendingCallouts.clear();
    for (AgentRuntimeMeta& M : Impl->EnemyMeta)
    {
        M.TickCalloutCode = M.OutOfBandCalloutCode;
        M.OutOfBandCalloutCode = P54_AI_CALLOUT_NONE;
        M.WantsGrenadeThisTick = false;
    }
    for (AgentRuntimeMeta& M : Impl->AlliedMeta)
    {
        M.TickCalloutCode = M.OutOfBandCalloutCode;
        M.OutOfBandCalloutCode = P54_AI_CALLOUT_NONE;
        M.WantsGrenadeThisTick = false;
    }

    // 4. Advance Core Tactical Squad AI (Enemy + Allied Sharing One Exclusive Blackboard)
    if (CleanDt > 0.0f)
    {
        SquadTacticsCoordinator::TickEnemySquad(
            Impl->EnemySquad,
            Impl->LastPlayerState,
            ActiveAct,
            Impl->World,
            Impl->SharedBlackboard,
            CleanDt,
            Impl->NowSec,
            Impl->PendingCallouts);

        SquadTacticsCoordinator::TickAlliedSquad(
            Impl->AlliedSquad,
            Impl->LastPlayerState,
            PrimaryEnemyThreat,
            ActiveAct,
            Impl->World,
            Impl->SharedBlackboard,
            CleanDt,
            Impl->NowSec,
            Impl->PendingCallouts);
    }

    // 5. Post-Process Enemies (Hit-Stagger Suppression, Aim Target, Grenade Intent, Peek/Crouch)
    for (std::size_t I = 0; I < Impl->EnemySquad.size(); ++I)
    {
        TacticalAgent& Enemy = Impl->EnemySquad[I];
        AgentRuntimeMeta& Meta = Impl->EnemyMeta[I];

        if (!Enemy.IsAlive)
        {
            Meta.HitStaggerSec = 0.0f;
            UpdatePeekAndCrouch(Enemy, Meta, Impl->World, CleanDt);
            continue;
        }

        if (Meta.HitStaggerSec > 0.0f)
        {
            Meta.HitStaggerSec = std::max(0.0f, Meta.HitStaggerSec - CleanDt);
            Enemy.FiredShotThisTick = false; // Flinching soldiers cannot accurately return fire
        }

        // Humanized aim target: NEVER leak unseen player coordinates when LKP is invalid
        if (Enemy.Memory.HasValidLKP)
        {
            const Vec3 SuppressPt = Enemy.Memory.GetBoundedSuppressTarget(Impl->NowSec);
            Meta.AimTargetCm = {SuppressPt.X, SuppressPt.Y, SuppressPt.Z + 125.0f};
        }
        else
        {
            const Vec3 Forward = Vec3::FromYawDeg(Enemy.FacingDeg);
            Meta.AimTargetCm = Enemy.Pos + Forward * 500.0f + Vec3{0.0f, 0.0f, 140.0f};
        }

        // Tactical OF-37 Grenade Throw Intent (flushes dug-in player out of cover)
        if (Meta.GrenadesRemaining > 0 &&
            Meta.HitStaggerSec <= 0.0f &&
            !Enemy.IsPinned() &&
            Enemy.ReloadRemainingSec <= 0.0f &&
            Enemy.State != EAgentState::EvadingGrenade &&
            Enemy.Memory.HasValidLKP &&
            (Impl->NowSec - Impl->LastEnemyGrenadeThrowSec) >= kGrenadeThrowCooldownSec)
        {
            const Vec3 TargetLkp = Enemy.Memory.GetBoundedSuppressTarget(Impl->NowSec);
            const float DistToTarget = Vec3::Dist2D(Enemy.Pos, TargetLkp);
            const bool DugInOrProlonged = (!Enemy.Memory.HasDirectLOS) ||
                                          (Enemy.Memory.TargetLocked && (Impl->NowSec - Enemy.Memory.FirstLockTimeSec) >= 4.5f);
            if (DugInOrProlonged &&
                DistToTarget >= kGrenadeMinThrowDistCm &&
                DistToTarget <= kGrenadeMaxThrowDistCm &&
                !IsAnySquadmateNearPoint(Impl->EnemySquad, TargetLkp, kGrenadeFriendlySafetyCm))
            {
                Meta.WantsGrenadeThisTick = true;
                --Meta.GrenadesRemaining;
                Impl->LastEnemyGrenadeThrowSec = Impl->NowSec;
            }
        }

        UpdatePeekAndCrouch(Enemy, Meta, Impl->World, CleanDt);
    }

    // 6. Post-Process Allies (Disciplined Covering Fire Clear of Player, Reload, Peek/Crouch)
    for (std::size_t I = 0; I < Impl->AlliedSquad.size(); ++I)
    {
        TacticalAgent& Ally = Impl->AlliedSquad[I];
        AgentRuntimeMeta& Meta = Impl->AlliedMeta[I];

        if (!Ally.IsAlive)
        {
            Meta.HitStaggerSec = 0.0f;
            UpdatePeekAndCrouch(Ally, Meta, Impl->World, CleanDt);
            continue;
        }

        if (Meta.HitStaggerSec > 0.0f)
        {
            Meta.HitStaggerSec = std::max(0.0f, Meta.HitStaggerSec - CleanDt);
        }

        if (Ally.ReloadRemainingSec > 0.0f)
        {
            Ally.ReloadRemainingSec = std::max(0.0f, Ally.ReloadRemainingSec - CleanDt);
            Ally.State = EAgentState::Reloading;
            Ally.Stance = EStance::Crouching;
            if (Ally.ReloadRemainingSec <= 0.0f)
            {
                Ally.AmmoInMag = Ally.Weapon.MagCapacity;
            }
        }

        Ally.FireCooldownSec = std::max(0.0f, Ally.FireCooldownSec - CleanDt);

        const bool CanEngage =
            FoundAliveEnemy &&
            Meta.HitStaggerSec <= 0.0f &&
            Ally.ReloadRemainingSec <= 0.0f &&
            !Ally.IsPinned() &&
            (Ally.State == EAgentState::SuppressingLKP || Ally.State == EAgentState::InCoverPeeking);

        if (FoundAliveEnemy)
        {
            const bool HasLosToEnemy = Impl->World.HasVisualLOS(
                Ally.GetEyePos(),
                {PrimaryEnemyThreat.X, PrimaryEnemyThreat.Y, PrimaryEnemyThreat.Z + 140.0f});
            Ally.Memory.HasDirectLOS = HasLosToEnemy;
            Ally.Memory.HasValidLKP = true;
            Ally.Memory.LastKnownPos = PrimaryEnemyThreat;
            Ally.Memory.LastSeenTimeSec = Impl->NowSec;
            if (HasLosToEnemy && !Ally.Memory.TargetLocked)
            {
                Ally.Memory.TargetLocked = true;
                Ally.Memory.FirstLockTimeSec = Impl->NowSec;
                Ally.Memory.AcquisitionShotsFired = 0;
            }
            Meta.AimTargetCm = {PrimaryEnemyThreat.X, PrimaryEnemyThreat.Y, PrimaryEnemyThreat.Z + 125.0f};
        }
        else
        {
            const Vec3 Forward = Vec3::FromYawDeg(Ally.FacingDeg);
            Meta.AimTargetCm = Ally.Pos + Forward * 500.0f + Vec3{0.0f, 0.0f, 140.0f};
        }

        if (CanEngage && Ally.FireCooldownSec <= 0.0f)
        {
            // Strict friendly-fire check: never shoot along a lane passing through the player
            const Vec3 ToEnemy = PrimaryEnemyThreat - Ally.Pos;
            const Vec3 ToPlayer = Impl->LastPlayerState.Position - Ally.Pos;
            const bool PlayerInLineOfFire =
                (ToPlayer.Length2D() < ToEnemy.Length2D()) &&
                (AngleBetween2DDeg(ToEnemy, ToPlayer) <= 15.0f);

            if (!PlayerInLineOfFire)
            {
                Ally.LastShotSpreadDeg = HumanizedPerception::ComputeAimSpreadDeg(Ally, Impl->NowSec);
                Ally.FiredShotThisTick = true;
                Ally.FireCooldownSec = Ally.Weapon.MinTimeBetweenShotsSec;
                if (Ally.Memory.HasDirectLOS)
                {
                    ++Ally.Memory.AcquisitionShotsFired;
                }

                CalloutEvent SuppEv;
                SuppEv.SpeakerId = Ally.AgentId;
                SuppEv.Faction = EFaction::VietMinh_PAVN;
                SuppEv.TelegraphId = CalloutIds::VI_Audio_Suppressing;
                SuppEv.AudioLocId = CalloutIds::VI_Audio_Suppressing;
                SuppEv.LineText = "Toi ban ap che! Tien di!";
                SuppEv.WorldPos = Ally.Pos;
                SuppEv.TimestampSec = Impl->NowSec;
                Impl->SharedBlackboard.TryEmitCallout(
                    SuppEv, TacticalAIConstants::StandardCalloutCooldownSec, Impl->PendingCallouts);

                --Ally.AmmoInMag;
                if (Ally.AmmoInMag <= 0)
                {
                    Ally.ReloadRemainingSec = Ally.Weapon.ReloadEmptySec;
                    Ally.State = EAgentState::Reloading;
                    Ally.Stance = EStance::Crouching;

                    CalloutEvent RelEv;
                    RelEv.SpeakerId = Ally.AgentId;
                    RelEv.Faction = EFaction::VietMinh_PAVN;
                    RelEv.TelegraphId = CalloutIds::VI_Audio_Reload;
                    RelEv.AudioLocId = CalloutIds::VI_Audio_Reload;
                    RelEv.LineText = "Thay dan! Yem tro!";
                    RelEv.WorldPos = Ally.Pos;
                    RelEv.TimestampSec = Impl->NowSec;
                    Impl->SharedBlackboard.TryEmitCallout(
                        RelEv, TacticalAIConstants::StandardCalloutCooldownSec, Impl->PendingCallouts);
                }
            }
        }

        // Allied Sapper grenade throw intent when enemy is fortified in range
        if (CanEngage &&
            Meta.GrenadesRemaining > 0 &&
            (Impl->NowSec - Impl->LastAllyGrenadeThrowSec) >= kGrenadeThrowCooldownSec)
        {
            const float DistToEnemy = Vec3::Dist2D(Ally.Pos, PrimaryEnemyThreat);
            const bool PlayerSafeFromBlast = Vec3::Dist2D(Impl->LastPlayerState.Position, PrimaryEnemyThreat) >= kGrenadeFriendlySafetyCm;
            if (DistToEnemy >= kGrenadeMinThrowDistCm &&
                DistToEnemy <= kGrenadeMaxThrowDistCm &&
                PlayerSafeFromBlast &&
                !IsAnySquadmateNearPoint(Impl->AlliedSquad, PrimaryEnemyThreat, kGrenadeFriendlySafetyCm))
            {
                Meta.WantsGrenadeThisTick = true;
                --Meta.GrenadesRemaining;
                Impl->LastAllyGrenadeThrowSec = Impl->NowSec;
            }
        }

        UpdatePeekAndCrouch(Ally, Meta, Impl->World, CleanDt);
    }

    // 7. Route Per-Tick Callout Events -> Per-Agent Integer Callout Codes
    for (const CalloutEvent& Ev : Impl->PendingCallouts)
    {
        const int32_t Code = MapCalloutToCode(Ev);
        if (Code == P54_AI_CALLOUT_NONE)
        {
            continue;
        }
        bool Matched = false;
        for (std::size_t I = 0; I < Impl->EnemySquad.size(); ++I)
        {
            if (Impl->EnemySquad[I].AgentId == Ev.SpeakerId)
            {
                if (Ev.IsCriticalTelegraph || Impl->EnemyMeta[I].TickCalloutCode == P54_AI_CALLOUT_NONE)
                {
                    Impl->EnemyMeta[I].TickCalloutCode = Code;
                }
                Matched = true;
                break;
            }
        }
        if (!Matched)
        {
            for (std::size_t I = 0; I < Impl->AlliedSquad.size(); ++I)
            {
                if (Impl->AlliedSquad[I].AgentId == Ev.SpeakerId)
                {
                    if (Ev.IsCriticalTelegraph || Impl->AlliedMeta[I].TickCalloutCode == P54_AI_CALLOUT_NONE)
                    {
                        Impl->AlliedMeta[I].TickCalloutCode = Code;
                    }
                    break;
                }
            }
        }
    }

    // 8. Pack Flat Output Structs (Zero Allocations)
    const int32_t TotalAgents = static_cast<int32_t>(Impl->EnemySquad.size() + Impl->AlliedSquad.size());
    if (out_agents == nullptr || max_agents <= 0)
    {
        return TotalAgents;
    }

    int32_t Written = 0;
    for (std::size_t I = 0; I < Impl->EnemySquad.size() && Written < max_agents; ++I)
    {
        FillAgentOutput(Impl->EnemySquad[I], Impl->EnemyMeta[I], *Impl, out_agents[Written++]);
    }
    for (std::size_t I = 0; I < Impl->AlliedSquad.size() && Written < max_agents; ++I)
    {
        FillAgentOutput(Impl->AlliedSquad[I], Impl->AlliedMeta[I], *Impl, out_agents[Written++]);
    }
    return Written;
}

} // extern "C"
