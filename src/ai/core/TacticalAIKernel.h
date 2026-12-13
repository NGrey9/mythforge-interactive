#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <optional>
#include <string>
#include <unordered_map>
#include <vector>

namespace Project54::AI
{
    // =========================================================================
    // Project: 54 — Pure C++20 Decoupled Tactical Squad & Enemy AI Kernel
    // =========================================================================
    // Coordinate system: Unreal Engine 5 Centimeters (cm), Z-Up
    //   +X = West (Hill A1 uphill assault), +Y = North, +Z = Up
    //   0 deg = +X, 90 deg = +Y, 180 deg = -X, 270 deg = -Y
    //
    // ZERO Unreal Engine header dependencies: compiles & unit-tests cleanly in
    // GitHub Codespaces ($0 Linux g++/clang++) or MSVC /std:c++20 /W4 /WX.
    // =========================================================================

    inline constexpr float kPi = 3.14159265358979323846f;
    inline constexpr float kDegToRad = kPi / 180.0f;
    inline constexpr float kRadToDeg = 180.0f / kPi;

    // -------------------------------------------------------------------------
    // Core 3D Math Primitives (UE5 cm)
    // -------------------------------------------------------------------------
    struct Vec3
    {
        float X = 0.0f;
        float Y = 0.0f;
        float Z = 0.0f;

        constexpr Vec3() = default;
        constexpr Vec3(float InX, float InY, float InZ) : X(InX), Y(InY), Z(InZ) {}

        constexpr Vec3 operator+(const Vec3& Rhs) const noexcept { return {X + Rhs.X, Y + Rhs.Y, Z + Rhs.Z}; }
        constexpr Vec3 operator-(const Vec3& Rhs) const noexcept { return {X - Rhs.X, Y - Rhs.Y, Z - Rhs.Z}; }
        constexpr Vec3 operator*(float Scalar) const noexcept { return {X * Scalar, Y * Scalar, Z * Scalar}; }
        constexpr Vec3 operator/(float Scalar) const noexcept { return {X / Scalar, Y / Scalar, Z / Scalar}; }

        Vec3& operator+=(const Vec3& Rhs) noexcept
        {
            X += Rhs.X;
            Y += Rhs.Y;
            Z += Rhs.Z;
            return *this;
        }

        [[nodiscard]] float LengthSq() const noexcept { return X * X + Y * Y + Z * Z; }
        [[nodiscard]] float Length() const noexcept { return std::sqrt(LengthSq()); }
        [[nodiscard]] float Length2DSq() const noexcept { return X * X + Y * Y; }
        [[nodiscard]] float Length2D() const noexcept { return std::sqrt(Length2DSq()); }

        [[nodiscard]] Vec3 Normalized(float Epsilon = 1e-4f) const noexcept
        {
            const float Len = Length();
            return (Len > Epsilon) ? Vec3{X / Len, Y / Len, Z / Len} : Vec3{1.0f, 0.0f, 0.0f};
        }

        [[nodiscard]] Vec3 Normalized2D(float Epsilon = 1e-4f) const noexcept
        {
            const float Len = Length2D();
            return (Len > Epsilon) ? Vec3{X / Len, Y / Len, 0.0f} : Vec3{1.0f, 0.0f, 0.0f};
        }

        [[nodiscard]] static constexpr float Dot(const Vec3& A, const Vec3& B) noexcept
        {
            return A.X * B.X + A.Y * B.Y + A.Z * B.Z;
        }

        [[nodiscard]] static constexpr float Dot2D(const Vec3& A, const Vec3& B) noexcept
        {
            return A.X * B.X + A.Y * B.Y;
        }

        [[nodiscard]] static float Dist(const Vec3& A, const Vec3& B) noexcept { return (A - B).Length(); }
        [[nodiscard]] static float Dist2D(const Vec3& A, const Vec3& B) noexcept { return (A - B).Length2D(); }

        [[nodiscard]] static Vec3 FromYawDeg(float YawDeg) noexcept
        {
            const float Rad = YawDeg * kDegToRad;
            return {std::cos(Rad), std::sin(Rad), 0.0f};
        }
    };

    [[nodiscard]] float AngleBetween2DDeg(const Vec3& A, const Vec3& B) noexcept;
    [[nodiscard]] float YawDegFromDir2D(const Vec3& Dir) noexcept;
    [[nodiscard]] float WrapAngleDeg(float AngleDeg) noexcept;

    // -------------------------------------------------------------------------
    // Tactical Constants (Locked to tactical-squad-ai-and-cover & Hill A1 Specs)
    // -------------------------------------------------------------------------
    struct TacticalAIConstants
    {
        // Humanized Perception (Zero Aimbot)
        static constexpr float FocusConeHalfAngleDeg = 27.5f;       // 55 deg total focus cone
        static constexpr float PeripheralConeHalfAngleDeg = 60.0f;  // 120 deg total peripheral cone
        static constexpr float FocusReactionMinSec = 0.28f;         // 280 ms minimum human focus reaction
        static constexpr float FocusReactionMaxSec = 0.45f;         // 450 ms maximum focus cone reaction
        static constexpr float PeripheralReactionMinSec = 0.70f;
        static constexpr float PeripheralReactionMaxSec = 1.20f;
        static constexpr float ProneDarkDetectionMultiplier = 2.20f;
        static constexpr float CrouchDetectionMultiplier = 1.38f;
        static constexpr float DarkInteriorDetectionMultiplier = 1.65f;
        static constexpr float BrightFlareDetectionMultiplier = 0.80f;
        static constexpr float MaxVisualRangeCm = 4500.0f;          // 45 m Hill A1 sightline envelope

        // Last Known Position (LKP) & Humanized Aim Spread
        static constexpr float LKPMaxExtrapolationSec = 0.60f;
        static constexpr float LKPMaxExtrapolationCm = 150.0f;
        static constexpr float MemoryExpirationSec = 14.0f;
        static constexpr float InitialAcquisitionSpreadDeg = 3.50f; // +/- 3.5 deg warning burst
        static constexpr float SustainedCombatSpreadDeg = 1.00f;    // +/- 1.0 deg settled aim
        static constexpr float LKPSuppressSpreadDeg = 4.50f;
        static constexpr float PinnedBlindFireSpreadDeg = 6.50f;
        static constexpr int InitialWarningBurstShots = 2;
        static constexpr float InitialWarningWindowSec = 1.00f;

        // EQS Cover Scoring Formula Weights
        // Score = 0.40*LOSBlock + 0.25*OptRange + 0.20*FlankGain - 0.15*Dist - 0.50*Exposed
        static constexpr float WeightBlocksThreatLOS = 0.40f;
        static constexpr float WeightOptimalWeaponRange = 0.25f;
        static constexpr float WeightFlankAngleGain = 0.20f;
        static constexpr float WeightDistancePenalty = 0.15f;
        static constexpr float WeightExposedToFlank = 0.50f;
        static constexpr float DistancePenaltyNormCm = 2500.0f;

        // Hard EQS Penalties & Anti-Oscillation Cooldown
        static constexpr float PenaltyReservedBySquadmate = -10000.0f;
        static constexpr float PenaltyAvoidPlayerBarrel = -1000.0f;
        static constexpr float PenaltyAvoidDoorwayJam = -1000.0f;
        static constexpr float PenaltyAvoidGrenadeBlast = -1000.0f;
        static constexpr float CoverSwitchCooldownSec = 2.50f;      // Strict >= 2.5s anti-oscillation floor
        static constexpr float PreviousCoverTabooSec = 6.50f;       // Prevents A -> B -> A ping-pong deadlocks
        static constexpr float PenaltyRecentCoverTaboo = -0.65f;
        static constexpr float MinCoverScoreGainToSwitch = 0.20f;
        static constexpr float FlankerMinAngleDeg = 45.0f;

        // Suppression & OF-37 / Thu Phao / Bom Ba Cang Evasion
        static constexpr float BulletWhizRadiusCm = 180.0f;
        static constexpr float DefaultNearMissSuppression = 25.0f;
        static constexpr float SuppressionDecayPerSec = 15.0f;
        static constexpr float SuppressionDuckThreshold = 60.0f;
        static constexpr float SuppressionRecoverThreshold = 35.0f;
        static constexpr float SuppressionSafetyFloor = 40.0f;
        static constexpr float WeightSuppressionSafetyBonus = 0.18f;
        static constexpr float WeightBreachFlankBonus = 0.24f;
        static constexpr float GrenadeDetectRadiusCm = 600.0f;      // weapons-1954-hill-a1.json AIScatterDetectRadiusCm
        static constexpr float GrenadeLethalRadiusCm = 380.0f;      // weapons-1954-hill-a1.json LethalBlastRadiusCm
        static constexpr float GrenadeSafeEscapeRadiusCm = 680.0f;
        static constexpr float BomBaCangDetectRadiusCm = 700.0f;    // weapons-full-campaign-1946-1954.json AIScatterDetectRadiusCm
        static constexpr float BomBaCangLethalRadiusCm = 420.0f;    // weapons-full-campaign-1946-1954.json LethalBlastRadiusCm
        static constexpr float BomBaCangSafeEscapeRadiusCm = 780.0f;
        static constexpr float GrenadeReactionDelaySec = 0.35f;

        // Friendly Squad Etiquette (Zero-Frustration Allies)
        static constexpr float PlayerMuzzleConeHalfAngleDeg = 18.0f; // +/- 18 deg
        static constexpr float PlayerMuzzleConeRangeCm = 400.0f;     // 400 cm
        static constexpr float FriendlyMaxConeExposureSec = 0.50f;
        static constexpr float DoorwayMinWidthCm = 110.0f;
        static constexpr float DoorwayMaxWidthCm = 145.0f;
        static constexpr float DoorwayHoldExclusionCm = 180.0f;
        static constexpr float DoorwayJamHalfDepthCm = 75.0f;
        static constexpr float AgentCapsuleRadiusCm = 34.0f;

        // Callout Anti-Spam Cooldowns (battlefield-callouts-vi-fr.md)
        static constexpr float StandardCalloutCooldownSec = 4.0f;
        static constexpr float FriendlyFireCalloutCooldownSec = 1.5f;
    };

    // -------------------------------------------------------------------------
    // Canonical Tactical Telegraph & Audio LOC IDs
    // -------------------------------------------------------------------------
    struct CalloutIds
    {
        // French Defenders (Primary non-HUD gameplay audio telegraphs)
        static constexpr const char* FR_Telegraph_Grenade = "LOC_FR_TAC_GRENADE";
        static constexpr const char* FR_Audio_Grenade = "LOC_FR_TAC_01";       // "Grenade!"
        static constexpr const char* FR_Audio_Reload = "LOC_FR_TAC_03";        // "Je recharge! Couvrez!"
        static constexpr const char* FR_Audio_FlankLeft = "LOC_FR_TAC_06";     // "Par la gauche! Contournez!"
        static constexpr const char* FR_Audio_FlankRight = "LOC_FR_TAC_07";    // "A droite, dans le boyau!"
        static constexpr const char* FR_Audio_Suppressing = "LOC_FR_TAC_10";   // "Clouez-les! Feu soutenu!"
        static constexpr const char* FR_Audio_Suppressed = "LOC_FR_TAC_11";    // "Baissez la tete! Trop de feu!"
        static constexpr const char* FR_Audio_ExplosiveCover = "LOC_FR_TAC_12";// "Explosif! A couvert!"
        static constexpr const char* FR_Audio_BlindFire = "LOC_FR_TAC_17";     // "Je vois rien! Tirez dans la fumee!"

        // Viet Minh Squadmates (To Xung Kich So 3)
        static constexpr const char* VI_Telegraph_Grenade = "LOC_VI_TAC_GRENADE";
        static constexpr const char* VI_Audio_Grenade = "LOC_VI_TAC_01";       // "Luu dan! Nam xuong!"
        static constexpr const char* VI_Audio_Reload = "LOC_VI_TAC_04";        // "Thay dan! Yem tro!"
        static constexpr const char* VI_Audio_Suppressing = "LOC_VI_TAC_06";   // "Toi ban ap che! Tien di!"
        static constexpr const char* VI_Audio_Suppressed = "LOC_VI_TAC_16";    // "Ban rat qua - khong ngang duoc!"
        static constexpr const char* VI_Audio_FriendlyFire = "LOC_VI_TAC_17";  // "Can than! Quan ta!"

        // Hanoi 1946 CQB Callouts (four-protagonists-1946-1954.md)
        static constexpr const char* VI_HN46_WallBreach = "LOC_VI_HN46_01";    // "Duc tuong xong roi! Luon sang!"
        static constexpr const char* VI_HN46_ArmoredCar = "LOC_VI_HN46_02";    // "Xe thiet giap! Dau pho Hang Dao!"
        static constexpr const char* VI_HN46_BomBaCang = "LOC_VI_HN46_03";     // "Yem tro! Toi om ba cang len!"
        static constexpr const char* VI_HN46_TramCover = "LOC_VI_HN46_04";     // "Nap sau tau dien! Sung may quet!"
        static constexpr const char* FR_HN46_AntiTank = "LOC_FR_HN46_01";      // "Mine antichar! Feu sur le coureur!"
        static constexpr const char* FR_HN46_DoorGrenade = "LOC_FR_HN46_02";   // "Barricade devant! Grenade dedans!"
        static constexpr const char* FR_HN46_WallBreach = "LOC_FR_HN46_03";    // "Ils passent par les murs! Repli!"
        static constexpr const char* FR_HN46_ReloadStreet = "LOC_FR_HN46_04";  // "Chargeur vide! Tenez la rue!"
    };

    // -------------------------------------------------------------------------
    // Domain Enumerations
    // -------------------------------------------------------------------------
    enum class EFaction : std::uint8_t
    {
        VietMinh_PAVN = 0,
        FrenchUnion_CEFEO = 1
    };

    enum class EArchetype : std::uint8_t
    {
        // Allied Viet Minh Squad (squad-roster-original.md)
        SQ_LEADER = 0,          // Pham Dinh Tung (PPSh-41)
        SQ_SAPPER = 1,          // Bui Xuan Loi (MAT-49 + Thu Phao)
        SQ_SUPPORT = 2,         // Doan Ngoc Tien (Mosin-Nagant M44)

        // French Union Garrison Defenders (squad-roster-original.md)
        FR_01_TrenchRifleman = 3,   // MAS-36
        FR_02_TrenchSweeper = 4,    // MAT-49 + OF-37
        FR_03_BunkerSuppressor = 5, // MAT-49 sustained burst
        FR_04_GarrisonNCO = 6       // MAT-49 + Flare + OF-37
    };

    enum class EStance : std::uint8_t
    {
        Standing = 0,   // Eye 165 cm, Total 180 cm
        Crouching = 1,  // Eye 105 cm, Total 118 cm
        Prone = 2       // Eye 32 cm,  Total 45 cm
    };

    enum class ESquadRole : std::uint8_t
    {
        Unassigned = 0,
        Suppressor = 1,
        Flanker = 2,
        PointEscort = 3,
        Overwatch = 4,
        EvadingGrenade = 5
    };

    enum class ECoverHeightType : std::uint8_t
    {
        Low110cm = 0,
        FiringStep110cm = 1,
        HighCorner = 2,
        BunkerSlit130cm = 3,
        HighLandmarkBanyan = 4,
        WindowSill110cm = 5,
        Balcony110cm = 6,
        BreachCorner = 7
    };

    enum class EAgentState : std::uint8_t
    {
        IdleHold = 0,
        MovingToCover = 1,
        InCoverPeeking = 2,
        SuppressingLKP = 3,
        FlankingBound = 4,
        PinnedDucking = 5,
        EvadingGrenade = 6,
        Reloading = 7,
        YieldingPlayerBarrel = 8,
        YieldingDoorway = 9
    };

    enum class EPerceptionZone : std::uint8_t
    {
        OutsideCone = 0,
        Peripheral120Deg = 1,
        Focus55Deg = 2
    };

    // -------------------------------------------------------------------------
    // Upstream Data Contracts (weapons-1954-hill-a1.json & blockout-coordinates.json)
    // -------------------------------------------------------------------------
    struct WeaponAIProfile
    {
        std::string WeaponId;
        float OptimalRangeMinCm = 600.0f;
        float OptimalRangeMaxCm = 2200.0f;
        float MaxEffectiveRangeCm = 3500.0f;
        float AIHearingRadiusCm = 9500.0f;
        float LoudnessDb = 158.0f;
        float MuzzleFlashDetectMultiplier = 1.8f;
        float NearMissSuppressionImpulse = 25.0f;
        float WhizRadiusAICm = 180.0f;
        float ReloadEmptySec = 3.0f;
        float MinTimeBetweenShotsSec = 0.12f;
        int MagCapacity = 32;
        int BurstMinShots = 3;
        int BurstMaxShots = 6;
        bool IsBoltAction = false;

        [[nodiscard]] static WeaponAIProfile MakeMosinM44();
        [[nodiscard]] static WeaponAIProfile MakeMAS36();
        [[nodiscard]] static WeaponAIProfile MakeMAT49();
        [[nodiscard]] static WeaponAIProfile MakePPSh41();
        [[nodiscard]] static WeaponAIProfile MakeOF37();
        [[nodiscard]] static WeaponAIProfile MakeStenMkII();
        [[nodiscard]] static WeaponAIProfile MakeFM2429LMG();
        [[nodiscard]] static WeaponAIProfile MakeRubyPistol();
        [[nodiscard]] static WeaponAIProfile MakeBomBaCang();
    };

    struct CoverNode
    {
        std::string Id;
        Vec3 Pos;
        float FacingDeg = 0.0f;
        ECoverHeightType HeightType = ECoverHeightType::Low110cm;
        bool CanLeanLeft = true;
        bool CanLeanRight = true;
        int Act = 1;
        std::string ZoneId;
        std::string Sector;
        std::string RequiredBreachWallId;
    };

    struct OccluderBox
    {
        std::string Id;
        Vec3 Min;
        Vec3 Max;
        std::string Role;
        std::string MaterialTag;
        int Act = 1;
        bool BlocksVision = true;
        bool BlocksBullets = true;
        bool IsPenetrableWood = false;
        bool IsBreachable = false;
        bool IsBreached = false;
    };

    struct LightingZone
    {
        std::string Id;
        Vec3 BoundsMin;
        Vec3 BoundsMax;
        float TargetEV100 = 0.0f;
        bool IsDarkInterior = false;
        int Act = 1;
    };

    struct DoorwayPortal
    {
        std::string Id;
        Vec3 Center;
        Vec3 Normal2D; // Unit vector pointing through the doorway passage
        float WidthCm = 120.0f;
        float HeightCm = 230.0f;
        int Act = 2;
        bool IsBreachOpening = false;
    };

    struct PlayerMuzzleState
    {
        Vec3 Position;
        Vec3 AimForward2D{1.0f, 0.0f, 0.0f};
        Vec3 Velocity;
        EStance Stance = EStance::Standing;
        bool IsFiringThisTick = false;
        bool IsMovingThroughDoorway = false;
        WeaponAIProfile ActiveWeapon = WeaponAIProfile::MakeMosinM44();
    };

    struct ActiveGrenadeThreat
    {
        std::uint32_t GrenadeId = 0;
        Vec3 Origin;
        EFaction ThrowerFaction = EFaction::VietMinh_PAVN;
        float LandedTimeSec = 0.0f;
        float FuseRemainingSec = 3.5f;
        float LethalRadiusCm = TacticalAIConstants::GrenadeLethalRadiusCm;
        float ScatterRadiusCm = TacticalAIConstants::GrenadeDetectRadiusCm;
        bool IsBomBaCang = false;
        bool Detonated = false;
    };

    struct CalloutEvent
    {
        std::string SpeakerId;
        EFaction Faction = EFaction::FrenchUnion_CEFEO;
        std::string TelegraphId;  // e.g. "LOC_FR_TAC_GRENADE"
        std::string AudioLocId;   // e.g. "LOC_FR_TAC_01" (maps 1:1 to callout-localization-vi-fr.json)
        std::string LineText;     // e.g. "Grenade!"
        Vec3 WorldPos;
        float TimestampSec = 0.0f;
        bool IsCriticalTelegraph = false;
    };

    // -------------------------------------------------------------------------
    // World Spatial Query Helper (3D Ray-AABB LOS & EV100 Lookup)
    // -------------------------------------------------------------------------
    struct TacticalWorld
    {
        std::vector<CoverNode> CoverNodes;
        std::vector<OccluderBox> Occluders;
        std::vector<LightingZone> LightingZones;
        std::vector<DoorwayPortal> Doorways;
        std::vector<std::string> BreachedWallIds;

        [[nodiscard]] bool SegmentIntersectsAABB(const Vec3& Start, const Vec3& End, const Vec3& BoxMin, const Vec3& BoxMax) const noexcept;
        [[nodiscard]] bool HasVisualLOS(const Vec3& FromPos, const Vec3& ToPos) const noexcept;
        [[nodiscard]] float GetTargetEV100At(const Vec3& Pos, bool* OutIsDarkInterior = nullptr) const noexcept;
        [[nodiscard]] const CoverNode* FindCoverById(const std::string& CoverId) const noexcept;
        [[nodiscard]] bool IsWallBreached(const std::string& WallId) const noexcept;
        [[nodiscard]] bool IsCoverUnlockedByBreach(const CoverNode& Node) const noexcept;
        bool BreachWall(const std::string& WallId, Vec3* OutBreachCenter = nullptr, float* OutBreachWidthCm = nullptr);
        void AutoDetectDoorwaysFromOccluders();
    };

    // -------------------------------------------------------------------------
    // Agent Perception Memory & Combat Runtime State
    // -------------------------------------------------------------------------
    struct TargetMemory
    {
        bool HasDirectLOS = false;
        bool TargetLocked = false;
        float Awareness = 0.0f;                  // [0.0 .. 1.0]
        Vec3 LastKnownPos;
        Vec3 LastKnownVelocity;
        float LastSeenTimeSec = -100.0f;
        float FirstLockTimeSec = -100.0f;
        int AcquisitionShotsFired = 0;
        bool HasValidLKP = false;
        bool IsAudioOnlyLKP = false;

        [[nodiscard]] Vec3 GetBoundedSuppressTarget(float NowSec) const noexcept;
    };

    struct AgentGrenadeReaction
    {
        std::uint32_t ActiveGrenadeId = 0;
        float FirstPerceivedTimeSec = -1.0f;
        bool TelegraphEmitted = false;
        bool EvasionActive = false;
        Vec3 EscapeTargetPos;
    };

    struct TacticalAgent
    {
        std::string AgentId;
        EFaction Faction = EFaction::FrenchUnion_CEFEO;
        EArchetype Archetype = EArchetype::FR_01_TrenchRifleman;
        WeaponAIProfile Weapon = WeaponAIProfile::MakeMAS36();

        Vec3 Pos;
        Vec3 Velocity;
        float FacingDeg = 180.0f;
        float MoveSpeedCmPerSec = 360.0f;
        float SprintSpeedCmPerSec = 520.0f;
        EStance Stance = EStance::Standing;
        bool IsAlive = true;

        ESquadRole Role = ESquadRole::Unassigned;
        EAgentState State = EAgentState::IdleHold;
        std::string ReservedCoverId;
        Vec3 MoveGoalPos;
        bool HasMoveGoal = false;

        // Combat & Suppression
        float Suppression = 0.0f;                // [0 .. 100]
        int AmmoInMag = 5;
        float ReloadRemainingSec = 0.0f;
        float FireCooldownSec = 0.0f;
        float LastShotSpreadDeg = TacticalAIConstants::InitialAcquisitionSpreadDeg;
        bool FiredShotThisTick = false;

        // Perception & Grenade Reaction
        TargetMemory Memory;
        AgentGrenadeReaction GrenadeReaction;

        // Friendly Etiquette Telemetry
        float ContinuousTimeInPlayerConeSec = 0.0f;
        float ContinuousTimeInDoorwaySec = 0.0f;

        [[nodiscard]] float GetEyeHeightCm() const noexcept;
        [[nodiscard]] Vec3 GetEyePos() const noexcept { return {Pos.X, Pos.Y, Pos.Z + GetEyeHeightCm()}; }
        [[nodiscard]] bool IsPinned() const noexcept { return Suppression >= TacticalAIConstants::SuppressionDuckThreshold; }
    };

    // -------------------------------------------------------------------------
    // Subsystem 1: Humanized Visual & Acoustic Perception (Anti-Aimbot)
    // -------------------------------------------------------------------------
    struct PerceptionConeResult
    {
        EPerceptionZone Zone = EPerceptionZone::OutsideCone;
        float AngleDeg = 180.0f;
        float DistanceCm = 0.0f;
    };

    class HumanizedPerception
    {
    public:
        [[nodiscard]] static PerceptionConeResult EvaluateVisualCone(
            const Vec3& ObserverEyePos,
            float ObserverFacingDeg,
            const Vec3& TargetPos) noexcept;

        [[nodiscard]] static float ComputeDetectionTimeMultiplier(
            float TargetEV100,
            bool IsDarkInterior,
            EStance TargetStance,
            bool TargetFiringMuzzleFlash,
            float MuzzleFlashMultiplier) noexcept;

        static void UpdateVisualPerception(
            TacticalAgent& Agent,
            const Vec3& TargetPos,
            const Vec3& TargetVelocity,
            EStance TargetStance,
            bool TargetFiringMuzzleFlash,
            const WeaponAIProfile& TargetWeapon,
            const TacticalWorld& World,
            float DtSec,
            float NowSec) noexcept;

        static bool ProcessWeaponFiredStimulus(
            TacticalAgent& Agent,
            const WeaponAIProfile& FiredWeapon,
            const Vec3& MuzzlePos,
            const TacticalWorld& World,
            float NowSec) noexcept;

        [[nodiscard]] static float ComputeAimSpreadDeg(
            const TacticalAgent& Agent,
            float NowSec) noexcept;
    };

    // -------------------------------------------------------------------------
    // Subsystem 2: Squad Blackboard (Exclusive Reservations & Cooldowns)
    // -------------------------------------------------------------------------
    class SquadBlackboard
    {
    public:
        [[nodiscard]] bool IsCoverReserved(const std::string& CoverId) const noexcept;
        [[nodiscard]] bool IsCoverReservedByOther(const std::string& CoverId, const std::string& AgentId) const noexcept;
        [[nodiscard]] std::optional<std::string> GetReservedCoverForAgent(const std::string& AgentId) const;

        [[nodiscard]] bool CanSwitchCover(const std::string& AgentId, float NowSec, bool IsLifeSafetyEmergency = false) const noexcept;
        [[nodiscard]] float GetTimeSinceLastCoverSwitch(const std::string& AgentId, float NowSec) const noexcept;
        [[nodiscard]] bool IsCoverInRecentTaboo(const std::string& AgentId, const std::string& CoverId, float NowSec) const noexcept;

        bool TryReserveCover(const std::string& AgentId, const std::string& CoverId, float NowSec, bool IsLifeSafetyEmergency = false);
        void ReleaseCoverForAgent(const std::string& AgentId);

        void RegisterGrenade(const ActiveGrenadeThreat& Grenade);
        void TickGrenades(float DtSec);
        void TickGrenadesAtTime(float DtSec, float NowSec);
        [[nodiscard]] const std::vector<ActiveGrenadeThreat>& GetActiveGrenades() const noexcept { return ActiveGrenades; }

        bool TryEmitCallout(const CalloutEvent& Event, float MinSpeakerCooldownSec, std::vector<CalloutEvent>& OutLog);

        [[nodiscard]] std::size_t CountDuplicateReservations() const noexcept;

    private:
        struct RecentCoverTaboo
        {
            std::string PreviousCoverId;
            float VacatedTimeSec = -1000.0f;
        };

        std::unordered_map<std::string, std::string> CoverToAgent;
        std::unordered_map<std::string, std::string> AgentToCover;
        std::unordered_map<std::string, float> AgentLastSwitchTimeSec;
        std::unordered_map<std::string, RecentCoverTaboo> AgentRecentTaboo;
        std::unordered_map<std::string, float> SpeakerLastCalloutTimeSec;
        std::unordered_map<std::string, float> SpeakerCalloutKeyLastTimeSec;
        std::vector<ActiveGrenadeThreat> ActiveGrenades;
        float LastGrenadeTickTimeSec = -1.0f;
    };

    // -------------------------------------------------------------------------
    // Subsystem 3: Friendly Safety Avoidance (Player Muzzle & Doorway Etiquette)
    // -------------------------------------------------------------------------
    class FriendlySafetyAvoidance
    {
    public:
        [[nodiscard]] static bool IsPointInPlayerMuzzleCone(
            const Vec3& Point,
            const PlayerMuzzleState& PlayerMuzzle,
            float HalfAngleDeg = TacticalAIConstants::PlayerMuzzleConeHalfAngleDeg,
            float RangeCm = TacticalAIConstants::PlayerMuzzleConeRangeCm) noexcept;

        [[nodiscard]] static Vec3 ComputeBarrelAvoidanceSteering(
            const Vec3& AgentPos,
            const PlayerMuzzleState& PlayerMuzzle) noexcept;

        [[nodiscard]] static bool IsPointNearDoorwayHoldZone(
            const Vec3& Point,
            const TacticalWorld& World,
            float ExclusionRadiusCm = TacticalAIConstants::DoorwayHoldExclusionCm,
            std::string* OutDoorwayId = nullptr) noexcept;

        [[nodiscard]] static bool IsPointInsideDoorwayCorridor(
            const Vec3& Point,
            const TacticalWorld& World,
            std::string* OutDoorwayId = nullptr) noexcept;

        [[nodiscard]] static Vec3 ComputeDoorwayYieldPosition(
            const Vec3& AgentPos,
            const DoorwayPortal& Doorway,
            const PlayerMuzzleState& PlayerMuzzle,
            float SideSign = 1.0f) noexcept;
    };

    // -------------------------------------------------------------------------
    // Subsystem 4: EQS Cover Scorer (Exact Tactical Formula)
    // -------------------------------------------------------------------------
    struct CoverScoreBreakdown
    {
        std::string CoverId;
        float BlocksThreatLOS = 0.0f;
        float OptimalWeaponRange = 0.0f;
        float FlankAngleGain = 0.0f;
        float DistancePenalty = 0.0f;
        float ExposedToFlank = 0.0f;
        float SuppressionSafetyBonus = 0.0f;
        float BreachFlankBonus = 0.0f;
        float HardPenalties = 0.0f;
        float FlankAngleDeg = 0.0f;
        float TotalScore = -10000.0f;
        bool Valid = false;
    };

    class EQSCoverScorer
    {
    public:
        [[nodiscard]] static CoverScoreBreakdown ScoreCoverNode(
            const TacticalAgent& Agent,
            const CoverNode& Node,
            const Vec3& ThreatPos,
            const Vec3& SquadAnchorPos,
            const TacticalWorld& World,
            const SquadBlackboard& Blackboard,
            const PlayerMuzzleState* OptionalPlayerMuzzle) noexcept;

        [[nodiscard]] static std::optional<CoverScoreBreakdown> SelectBestCover(
            const TacticalAgent& Agent,
            const Vec3& ThreatPos,
            const Vec3& SquadAnchorPos,
            int ActiveActFilter,
            const TacticalWorld& World,
            const SquadBlackboard& Blackboard,
            const PlayerMuzzleState* OptionalPlayerMuzzle,
            float NowSec,
            bool ForceReevaluate = false) noexcept;
    };

    // -------------------------------------------------------------------------
    // Subsystem 5: Fire-and-Maneuver Squad Coordinator
    // -------------------------------------------------------------------------
    class SquadTacticsCoordinator
    {
    public:
        static void AssignFireAndManeuverRoles(
            std::vector<TacticalAgent>& SquadAgents,
            const Vec3& ThreatLKP) noexcept;

        static void ApplyBulletNearMissSuppression(
            TacticalAgent& Agent,
            const WeaponAIProfile& IncomingWeapon,
            float PassDistanceCm,
            float NowSec,
            SquadBlackboard& Blackboard,
            std::vector<CalloutEvent>& OutCallouts);

        static void UpdateSuppressionDecay(TacticalAgent& Agent, float DtSec) noexcept;

        static bool UpdateGrenadeEvasion(
            TacticalAgent& Agent,
            const TacticalWorld& World,
            SquadBlackboard& Blackboard,
            float NowSec,
            std::vector<CalloutEvent>& OutCallouts);

        static void TickEnemySquad(
            std::vector<TacticalAgent>& EnemySquad,
            const PlayerMuzzleState& PlayerState,
            int ActiveAct,
            const TacticalWorld& World,
            SquadBlackboard& EnemyBlackboard,
            float DtSec,
            float NowSec,
            std::vector<CalloutEvent>& OutCallouts);

        static void TickAlliedSquad(
            std::vector<TacticalAgent>& AlliedSquad,
            const PlayerMuzzleState& PlayerState,
            const Vec3& PrimaryEnemyThreatPos,
            int ActiveAct,
            const TacticalWorld& World,
            SquadBlackboard& AlliedBlackboard,
            float DtSec,
            float NowSec,
            std::vector<CalloutEvent>& OutCallouts);
    };

} // namespace Project54::AI
