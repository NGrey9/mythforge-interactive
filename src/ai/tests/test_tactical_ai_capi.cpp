#include "../core/TacticalAIKernelCAPI.h"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

namespace
{
    int gFailures = 0;

    void Check(bool Cond, const char* Label, const std::string& Detail = "")
    {
        if (!Cond)
        {
            ++gFailures;
            std::cerr << "[FAIL] " << Label;
            if (!Detail.empty())
            {
                std::cerr << " -> " << Detail;
            }
            std::cerr << "\n";
        }
    }

    bool ApproxEqual(float A, float B, float Eps = 1e-3f) noexcept
    {
        return std::fabs(A - B) <= Eps;
    }

    bool IsPointInPlayerCone(const float Point[3], const P54AIPlayerStateC& Player) noexcept
    {
        const float Dx = Point[0] - Player.pos_cm[0];
        const float Dy = Point[1] - Player.pos_cm[1];
        const float Dz = Point[2] - Player.pos_cm[2];
        const float Dist2D = std::hypot(Dx, Dy);
        if (Dist2D < 1.0f || Dist2D > 400.0f || std::fabs(Dz) > 220.0f)
        {
            return false;
        }
        const float FwdLen = std::hypot(Player.aim_forward_cm[0], Player.aim_forward_cm[1]);
        const float Fx = (FwdLen > 1e-4f) ? (Player.aim_forward_cm[0] / FwdLen) : 1.0f;
        const float Fy = (FwdLen > 1e-4f) ? (Player.aim_forward_cm[1] / FwdLen) : 0.0f;
        const float Dot = std::max(-1.0f, std::min(1.0f, (Dx / Dist2D) * Fx + (Dy / Dist2D) * Fy));
        const float AngleDeg = std::acos(Dot) * (180.0f / 3.14159265358979323846f);
        return AngleDeg <= 18.0f;
    }

    const P54AIAgentOutC* FindAgent(const P54AIAgentOutC* Arr, int32_t Count, int32_t AgentId) noexcept
    {
        for (int32_t I = 0; I < Count; ++I)
        {
            if (Arr[I].agent_id == AgentId)
            {
                return &Arr[I];
            }
        }
        return nullptr;
    }

    struct CoverSwitchTracker
    {
        int32_t LastCoverId = -1;
        int32_t PrevCoverId = -1;
        float LastSwitchTimeSec = -1000.0f;
        float PrevVacatedTimeSec = -1000.0f;
        bool WasEvadingGrenade = false;
    };

    void TestCoordinateHelpersAndDefensiveAPI()
    {
        // 1. Godot (Y-up m, -Z fwd) <-> AI (Z-up cm, +X fwd) round-trip
        float AiCm[3] = {0.0f, 0.0f, 0.0f};
        float GodotM[3] = {0.0f, 0.0f, 0.0f};

        // Godot Hill A1 Shot 1 spawn: (0.0, 0.0, +2.6m) -> AI (-260, 0, 0) cm
        p54_ai_godot_pos_to_cm(0.0f, 0.0f, 2.6f, AiCm);
        Check(ApproxEqual(AiCm[0], -260.0f) && ApproxEqual(AiCm[1], 0.0f) && ApproxEqual(AiCm[2], 0.0f),
              "CoordHelper Godot->AI Shot1 Spawn");

        // Enemy at Godot (+2.45m right, +0.75m up, -9.20m fwd) -> AI (+920, +245, +75) cm
        p54_ai_godot_pos_to_cm(2.45f, 0.75f, -9.20f, AiCm);
        Check(ApproxEqual(AiCm[0], 920.0f) && ApproxEqual(AiCm[1], 245.0f) && ApproxEqual(AiCm[2], 75.0f),
              "CoordHelper Godot->AI Enemy Pos");

        p54_ai_cm_to_godot_pos(AiCm[0], AiCm[1], AiCm[2], GodotM);
        Check(ApproxEqual(GodotM[0], 2.45f) && ApproxEqual(GodotM[1], 0.75f) && ApproxEqual(GodotM[2], -9.20f),
              "CoordHelper AI->Godot RoundTrip");

        float AiDir[3] = {0.0f, 0.0f, 0.0f};
        float GodotDir[3] = {0.0f, 0.0f, 0.0f};
        p54_ai_godot_dir_to_ai(0.5f, 0.0f, -0.8660254f, AiDir);
        p54_ai_ai_dir_to_godot(AiDir[0], AiDir[1], AiDir[2], GodotDir);
        Check(ApproxEqual(AiDir[0], 0.8660254f) && ApproxEqual(AiDir[1], 0.5f) &&
              ApproxEqual(GodotDir[0], 0.5f) && ApproxEqual(GodotDir[2], -0.8660254f),
              "CoordHelper Dir RoundTrip");

        Check(ApproxEqual(p54_ai_yaw_to_godot_deg(30.0f), -30.0f) &&
              ApproxEqual(p54_ai_godot_yaw_to_ai_deg(-30.0f), 30.0f),
              "CoordHelper Yaw Sign Parity");

        // 2. Null-pointer safety
        p54_ai_destroy_world(nullptr);
        p54_ai_reset_hill_a1_shot1(nullptr);
        Check(p54_ai_register_cover_node(nullptr, 1, 0, 0, 0, 0, 0, 1, 1, 4) == -1, "Null world register_cover");
        Check(p54_ai_spawn_agent(nullptr, 1, 1, 3, 0, 0, 0) == 0, "Null world spawn_agent");
        Check(p54_ai_apply_damage(nullptr, 1, 50.0f, 1, 0, 0, 0) == 0, "Null world apply_damage");
        Check(p54_ai_tick(nullptr, 0.05f, nullptr, nullptr, 0) == 0, "Null world tick");
    }

} // namespace

int main()
{
    TestCoordinateHelpersAndDefensiveAPI();

    void* World = p54_ai_create_world();
    Check(World != nullptr, "p54_ai_create_world returned non-null handle");
    if (World == nullptr)
    {
        return 1;
    }

    // 1. Preload Hill A1 Shot 1 diorama + register 1 custom cover node
    p54_ai_reset_hill_a1_shot1(World);
    const int32_t CustomCoverId = p54_ai_register_cover_node(
        World, 17, 1280.0f, -60.0f, 105.0f, 180.0f,
        P54_AI_COVER_LOW_110CM, 1, 1, 4);
    Check(CustomCoverId == 17, "Custom cover node registered with explicit ID 17");

    // 2. Spawn 6 French Union enemies + 2 Viet Minh allies
    const int32_t SpawnOk =
        p54_ai_spawn_agent(World, 101, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_BUNKER_SUPPRESSOR, 1060.0f,  -90.0f, 90.0f) &
        p54_ai_spawn_agent(World, 102, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_TRENCH_RIFLEMAN,   1120.0f,  170.0f, 95.0f) &
        p54_ai_spawn_agent(World, 103, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_TRENCH_SWEEPER,     790.0f, -250.0f, 60.0f) &
        p54_ai_spawn_agent(World, 104, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_GARRISON_NCO,       910.0f,  250.0f, 75.0f) &
        p54_ai_spawn_agent(World, 105, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_TRENCH_RIFLEMAN,    870.0f, -510.0f, 70.0f) &
        p54_ai_spawn_agent(World, 106, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_TRENCH_SWEEPER,     930.0f,  530.0f, 80.0f) &
        p54_ai_spawn_agent(World,   1, P54_AI_FACTION_VIET_MINH,    P54_AI_ARCH_SQ_LEADER,             -20.0f,    0.0f,  0.0f) &
        p54_ai_spawn_agent(World,   2, P54_AI_FACTION_VIET_MINH,    P54_AI_ARCH_SQ_SAPPER,             200.0f,   10.0f, 10.0f);
    Check(SpawnOk == 1, "Spawned 6 French Union enemies + 2 Viet Minh allies");

    // Duplicate ID must be rejected
    Check(p54_ai_spawn_agent(World, 101, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_TRENCH_RIFLEMAN, 0, 0, 0) == 0,
          "Duplicate agent_id rejected cleanly");

    // Simulation telemetry across 2,000 ticks @ 0.05s = 100.0s
    constexpr int kTotalTicks = 2000;
    constexpr float kDtSec = 0.05f;
    std::array<P54AIAgentOutC, 16> Agents{};

    int DoubleBookedTicks = 0;
    int CoverCooldownViolations = 0;
    int CoverPingPongDeadlocks = 0;
    int RoleSplitTicks = 0;
    int FirstDirectLosShotCount = 0;
    int FirstShotAimbotViolations = 0;
    float MinFirstShotSpreadDeg = 999.0f;
    float MinSettledSpreadDeg = 999.0f;
    int WallhackDirectLosInBunker = 0;

    bool SuppressedPinnedObserved = false;
    bool SuppressedCalloutObserved = false;
    bool ReloadObserved = false;
    bool GrenadeThrowIntentObserved = false;
    bool PeekSideObserved = false;

    // Grenade evasion tracking (2 separate grenades tossed at ticks 520 and 680)
    struct GrenadeTestRecord
    {
        int TriggerTick = -1;
        float LandedTimeSec = -1.0f;
        int TargetAgentId = -1;
        bool EvasionTriggered = false;
        bool CalloutTriggered = false;
        float ReactionDelaySec = -1.0f;
    };
    std::array<GrenadeTestRecord, 2> GrenadeTests{{
        {520, -1.0f, 103, false, false, -1.0f},
        {680, -1.0f, 104, false, false, -1.0f}
    }};

    // Friendly etiquette tracking (muzzle cone <= 0.50s, doorway yield)
    std::unordered_map<int32_t, float> AllyConeExposureSec;
    float MaxAllyConeExposureSec = 0.0f;
    int AllyConeEscapeEvents = 0;
    int AllyDoorwayYieldEvents = 0;
    std::unordered_map<int32_t, bool> AllyWasInCone;

    // Hit stagger & lethal ragdoll checks
    bool NonLethalStaggerObserved = false;
    bool StaggerSuppressedFire = false;
    bool LethalRagdoll105Observed = false;
    bool LethalRagdoll106Observed = false;

    // Anti-oscillation & first-shot trackers
    std::unordered_map<int32_t, CoverSwitchTracker> CoverTrackers;
    std::unordered_map<int32_t, bool> EnemyFirstDirectShotRecorded;

    // High-resolution performance timing
    double TotalTickMs = 0.0;
    double MaxTickMs = 0.0;

    P54AIPlayerStateC Player{};
    Player.pos_cm[0] = -240.0f;
    Player.pos_cm[1] = -180.0f;
    Player.pos_cm[2] = 0.0f;
    Player.aim_forward_cm[0] = 1.0f;
    Player.aim_forward_cm[1] = 0.0f;
    Player.aim_forward_cm[2] = 0.0f;
    Player.stance = P54_AI_STANCE_STANDING;
    Player.is_firing = 0;
    Player.is_indoor = 1;
    Player.active_weapon_code = P54_AI_WEAPON_MOSIN_M44;
    Player.active_act = 4;

    int32_t LastCount = 0;

    for (int Tick = 0; Tick < kTotalTicks; ++Tick)
    {
        const float SimTimeSec = static_cast<float>(Tick + 1) * kDtSec;
        Player.is_firing = 0;
        Player.velocity_cm_s[0] = 0.0f;
        Player.velocity_cm_s[1] = 0.0f;
        Player.velocity_cm_s[2] = 0.0f;

        // ---------------------------------------------------------------------
        // Scripted Dynamic Combat Phases Across 2,000 Ticks
        // ---------------------------------------------------------------------
        if (Tick < 40)
        {
            // Phase 1A: Player deep behind solid concrete bunker wall (zero doorway diagonal LOS!)
            Player.pos_cm[0] = -240.0f;
            Player.pos_cm[1] = -340.0f;
            Player.pos_cm[2] = 0.0f;
            Player.aim_forward_cm[0] = 1.0f;
            Player.aim_forward_cm[1] = 0.0f;
            Player.is_indoor = 1;

            if (Tick == 10)
            {
                // Gunshot inside bunker: enemies hear sound -> LKP bearing only, NO wallhack LOS!
                p54_ai_notify_sound(World, Player.pos_cm[0], Player.pos_cm[1], Player.pos_cm[2],
                                    164.0f, P54_AI_FACTION_VIET_MINH);
            }
        }
        else if (Tick < 200)
        {
            // Phase 1B: Emerge into bright dawn doorway -> Ally 2 is in +/-18 deg / 400 cm cone!
            Player.pos_cm[0] = 100.0f;
            Player.pos_cm[1] = 0.0f;
            Player.pos_cm[2] = 10.0f;
            Player.aim_forward_cm[0] = 1.0f;
            Player.aim_forward_cm[1] = 0.0f;
            Player.is_indoor = 0;
        }
        else if (Tick < 500)
        {
            // Phase 2: Mid-slope firefight + bullet whiz suppression + intentional barrel sweep on Ally 1
            const float PhaseT = static_cast<float>(Tick - 200) * kDtSec;
            Player.pos_cm[0] = 180.0f + 50.0f * std::sin(PhaseT * 0.45f);
            Player.pos_cm[1] = 75.0f * std::sin(PhaseT * 0.35f);
            Player.pos_cm[2] = 12.0f;
            Player.aim_forward_cm[0] = 1.0f;
            Player.aim_forward_cm[1] = 0.0f;
            Player.is_indoor = 0;
            if ((Tick % 25) == 0)
            {
                Player.is_firing = 1;
            }

            if (Tick == 260 || Tick == 261 || Tick == 262)
            {
                // 3 near-miss rifle cracks (+75 suppression >= 60 -> pinned behind cover!)
                p54_ai_notify_bullet_whiz(World, 101, 95.0f);
                p54_ai_notify_bullet_whiz(World, 105, 85.0f);
            }

            // At tick 340, hold a fixed firing lane directly across Ally 1 at 200 cm range for 15 ticks
            // (Ally 1 must sidestep OUT of this fixed +/-18 deg / 400 cm cone in <= 0.50s!)
            static float HoldLanePos1[3] = {0.0f, 0.0f, 0.0f};
            static float HoldLaneDir1[2] = {1.0f, 0.0f};
            if (Tick == 340 && LastCount > 0)
            {
                if (const P54AIAgentOutC* Ally1 = FindAgent(Agents.data(), LastCount, 1))
                {
                    HoldLanePos1[0] = Ally1->pos_cm[0] - 200.0f;
                    HoldLanePos1[1] = Ally1->pos_cm[1];
                    HoldLanePos1[2] = Ally1->pos_cm[2];
                    HoldLaneDir1[0] = 1.0f;
                    HoldLaneDir1[1] = 0.0f;
                }
            }
            if (Tick >= 340 && Tick < 355)
            {
                Player.pos_cm[0] = HoldLanePos1[0];
                Player.pos_cm[1] = HoldLanePos1[1];
                Player.pos_cm[2] = HoldLanePos1[2];
                Player.aim_forward_cm[0] = HoldLaneDir1[0];
                Player.aim_forward_cm[1] = HoldLaneDir1[1];
            }

            // At tick 420, hold a fixed firing lane directly across Ally 2 at 200 cm range for 15 ticks
            static float HoldLanePos2[3] = {0.0f, 0.0f, 0.0f};
            static float HoldLaneDir2[2] = {1.0f, 0.0f};
            if (Tick == 420 && LastCount > 0)
            {
                if (const P54AIAgentOutC* Ally2 = FindAgent(Agents.data(), LastCount, 2))
                {
                    HoldLanePos2[0] = Ally2->pos_cm[0] - 200.0f;
                    HoldLanePos2[1] = Ally2->pos_cm[1];
                    HoldLanePos2[2] = Ally2->pos_cm[2];
                    HoldLaneDir2[0] = 1.0f;
                    HoldLaneDir2[1] = 0.0f;
                }
            }
            if (Tick >= 420 && Tick < 435)
            {
                Player.pos_cm[0] = HoldLanePos2[0];
                Player.pos_cm[1] = HoldLanePos2[1];
                Player.pos_cm[2] = HoldLanePos2[2];
                Player.aim_forward_cm[0] = HoldLaneDir2[0];
                Player.aim_forward_cm[1] = HoldLaneDir2[1];
            }
        }
        else if (Tick < 800)
        {
            // Phase 3: OF-37 Grenade evasion tests
            Player.pos_cm[0] = 210.0f;
            Player.pos_cm[1] = -30.0f;
            Player.pos_cm[2] = 12.0f;
            Player.aim_forward_cm[0] = 1.0f;
            Player.aim_forward_cm[1] = 0.0f;

            for (GrenadeTestRecord& GTest : GrenadeTests)
            {
                if (Tick == GTest.TriggerTick && LastCount > 0)
                {
                    if (const P54AIAgentOutC* Target = FindAgent(Agents.data(), LastCount, GTest.TargetAgentId))
                    {
                        GTest.LandedTimeSec = static_cast<float>(Tick) * kDtSec;
                        p54_ai_notify_grenade(
                            World,
                            Target->pos_cm[0] + 45.0f,
                            Target->pos_cm[1] + 20.0f,
                            Target->pos_cm[2],
                            3.5f);
                    }
                }
            }
        }
        else if (Tick < 1200)
        {
            // Phase 4: Hit stagger (non-lethal) & lethal ragdoll trigger
            Player.pos_cm[0] = 240.0f;
            Player.pos_cm[1] = 20.0f;
            Player.pos_cm[2] = 15.0f;
            Player.aim_forward_cm[0] = 1.0f;
            Player.aim_forward_cm[1] = 0.0f;

            if (Tick == 850)
            {
                const int32_t Res = p54_ai_apply_damage(
                    World, 105, 45.0f, P54_AI_HITZONE_TORSO, 320.0f, 40.0f, 60.0f);
                Check(Res == 1, "Non-lethal Torso damage returns 1");
            }
            if (Tick == 870)
            {
                const int32_t Res = p54_ai_apply_damage(
                    World, 105, 250.0f, P54_AI_HITZONE_HEAD, 680.0f, -90.0f, 120.0f);
                Check(Res == 2, "Lethal Headshot returns 2 (ragdoll trigger)");
                // Subsequent damage on dead agent must return 0
                Check(p54_ai_apply_damage(World, 105, 50.0f, P54_AI_HITZONE_TORSO, 0, 0, 0) == 0,
                      "Damage on dead agent ignored");
            }
            if (Tick == 960)
            {
                Check(p54_ai_apply_damage(World, 106, 55.0f, P54_AI_HITZONE_TORSO, 260.0f, 10.0f, 30.0f) == 1,
                      "First Torso hit on 106 non-lethal");
            }
            if (Tick == 972)
            {
                Check(p54_ai_apply_damage(World, 106, 60.0f, P54_AI_HITZONE_TORSO, 510.0f, 35.0f, 90.0f) == 2,
                      "Second Torso hit on 106 lethal ragdoll");
            }
        }
        else
        {
            // Phase 5: Extended dynamic maneuver & flanking pressure (ticks 1200..1999)
            const float PhaseT = static_cast<float>(Tick - 1200) * kDtSec;
            Player.pos_cm[0] = 280.0f + 130.0f * std::sin(PhaseT * 0.22f);
            Player.pos_cm[1] = 175.0f * std::cos(PhaseT * 0.19f);
            Player.pos_cm[2] = 20.0f;
            Player.aim_forward_cm[0] = 0.96f;
            Player.aim_forward_cm[1] = 0.28f * std::sin(PhaseT * 0.31f);
            Player.velocity_cm_s[0] = 28.0f * std::cos(PhaseT * 0.22f);
            Player.velocity_cm_s[1] = -33.0f * std::sin(PhaseT * 0.19f);
            if ((Tick % 30) == 0)
            {
                Player.is_firing = 1;
            }
        }

        // ---------------------------------------------------------------------
        // Execute C-ABI Tick & Measure Microsecond Performance
        // ---------------------------------------------------------------------
        const auto T0 = std::chrono::steady_clock::now();
        LastCount = p54_ai_tick(World, kDtSec, &Player, Agents.data(), static_cast<int32_t>(Agents.size()));
        const auto T1 = std::chrono::steady_clock::now();

        const double TickMs = std::chrono::duration<double, std::milli>(T1 - T0).count();
        TotalTickMs += TickMs;
        MaxTickMs = std::max(MaxTickMs, TickMs);

        Check(LastCount == 8, "p54_ai_tick returns all 8 spawned agent slots");

        // ---------------------------------------------------------------------
        // Audit All Tactical Invariants On This Tick
        // ---------------------------------------------------------------------
        std::unordered_set<int32_t> UsedCoversThisTick;
        int SuppressorsAlive = 0;
        int FlankersAlive = 0;

        for (int32_t I = 0; I < LastCount; ++I)
        {
            const P54AIAgentOutC& A = Agents[I];

            // 1. Exclusive Cover Reservation Check (Enemies + Allies Combined)
            if (A.alive && A.reserved_cover_id >= 0)
            {
                if (!UsedCoversThisTick.insert(A.reserved_cover_id).second)
                {
                    ++DoubleBookedTicks;
                }
            }

            // 2. Cover Anti-Oscillation & >= 2.5s Cooldown Check
            if (A.alive)
            {
                CoverSwitchTracker& Tr = CoverTrackers[A.agent_id];
                const bool IsEvading = (A.state_enum == P54_AI_STATE_EVADING_GRENADE);
                const bool IsYielding = (A.state_enum == P54_AI_STATE_YIELDING_PLAYER_BARREL ||
                                         A.state_enum == P54_AI_STATE_YIELDING_DOORWAY);

                if (A.reserved_cover_id >= 0 && Tr.LastCoverId >= 0 && A.reserved_cover_id != Tr.LastCoverId)
                {
                    const bool EmergencySwitch = IsEvading || Tr.WasEvadingGrenade || IsYielding;
                    if (!EmergencySwitch)
                    {
                        const float ElapsedSinceSwitch = SimTimeSec - Tr.LastSwitchTimeSec;
                        if (ElapsedSinceSwitch < 2.50f - 1e-3f)
                        {
                            ++CoverCooldownViolations;
                        }
                        if (A.reserved_cover_id == Tr.PrevCoverId &&
                            (SimTimeSec - Tr.PrevVacatedTimeSec) < 6.50f - 1e-3f)
                        {
                            ++CoverPingPongDeadlocks;
                        }
                    }
                    Tr.PrevCoverId = Tr.LastCoverId;
                    Tr.PrevVacatedTimeSec = SimTimeSec;
                    Tr.LastCoverId = A.reserved_cover_id;
                    Tr.LastSwitchTimeSec = SimTimeSec;
                }
                else if (A.reserved_cover_id >= 0 && Tr.LastCoverId < 0)
                {
                    Tr.LastCoverId = A.reserved_cover_id;
                    Tr.LastSwitchTimeSec = SimTimeSec;
                }
                Tr.WasEvadingGrenade = IsEvading;
            }

            // 3. Enemy-Specific Audits
            if (A.faction == P54_AI_FACTION_FRENCH_UNION)
            {
                if (A.alive)
                {
                    if (A.role_enum == P54_AI_ROLE_SUPPRESSOR) ++SuppressorsAlive;
                    if (A.role_enum == P54_AI_ROLE_FLANKER)    ++FlankersAlive;

                    // Bunker wallhack check (ticks 0..39: player is behind solid concrete wall)
                    if (Tick < 40 && A.has_direct_los != 0)
                    {
                        ++WallhackDirectLosInBunker;
                    }

                    // First-shot warning spread check (>= 3.0 deg on initial direct-LOS detection)
                    if (A.wants_fire != 0 && A.has_direct_los != 0)
                    {
                        if (!EnemyFirstDirectShotRecorded[A.agent_id])
                        {
                            EnemyFirstDirectShotRecorded[A.agent_id] = true;
                            ++FirstDirectLosShotCount;
                            MinFirstShotSpreadDeg = std::min(MinFirstShotSpreadDeg, A.fire_spread_deg);
                            if (A.fire_spread_deg < 3.0f)
                            {
                                ++FirstShotAimbotViolations;
                            }
                        }
                        else
                        {
                            MinSettledSpreadDeg = std::min(MinSettledSpreadDeg, A.fire_spread_deg);
                        }
                    }

                    if ((A.agent_id == 101 || A.agent_id == 105) &&
                        A.suppression_0_100 >= 60.0f && A.state_enum == P54_AI_STATE_PINNED_DUCKING)
                    {
                        SuppressedPinnedObserved = true;
                    }
                    if ((A.agent_id == 101 || A.agent_id == 105) &&
                        A.callout_code == P54_AI_CALLOUT_FR_SUPPRESSED)
                    {
                        SuppressedCalloutObserved = true;
                    }
                    if (A.wants_reload != 0)
                    {
                        ReloadObserved = true;
                    }
                    if (A.wants_grenade != 0)
                    {
                        GrenadeThrowIntentObserved = true;
                    }
                    if (A.peek_side == -1 || A.peek_side == 1)
                    {
                        PeekSideObserved = true;
                    }

                    // Grenade evasion timing audit
                    for (GrenadeTestRecord& GTest : GrenadeTests)
                    {
                        if (GTest.LandedTimeSec >= 0.0f && A.agent_id == GTest.TargetAgentId && !GTest.EvasionTriggered)
                        {
                            if (A.state_enum == P54_AI_STATE_EVADING_GRENADE)
                            {
                                GTest.EvasionTriggered = true;
                                GTest.ReactionDelaySec = SimTimeSec - GTest.LandedTimeSec;
                            }
                            if (A.callout_code == P54_AI_CALLOUT_FR_GRENADE)
                            {
                                GTest.CalloutTriggered = true;
                            }
                        }
                        else if (GTest.LandedTimeSec >= 0.0f && A.agent_id == GTest.TargetAgentId &&
                                 A.callout_code == P54_AI_CALLOUT_FR_GRENADE)
                        {
                            GTest.CalloutTriggered = true;
                        }
                    }
                }

                // Hit-stagger & lethal ragdoll verification
                if (A.agent_id == 105 && Tick == 850)
                {
                    if (ApproxEqual(A.health, 55.0f) && A.alive == 1 &&
                        A.hit_stagger_sec > 0.30f && A.ragdoll_active == 0)
                    {
                        NonLethalStaggerObserved = true;
                    }
                    if (A.wants_fire == 0)
                    {
                        StaggerSuppressedFire = true;
                    }
                }
                if (A.agent_id == 105 && Tick == 870)
                {
                    if (ApproxEqual(A.health, 0.0f) && A.alive == 0 &&
                        A.ragdoll_active == 1 && A.reserved_cover_id == -1 &&
                        ApproxEqual(A.ragdoll_impulse_cm_s[0], 680.0f))
                    {
                        LethalRagdoll105Observed = true;
                    }
                }
                if (A.agent_id == 106 && Tick == 972)
                {
                    if (ApproxEqual(A.health, 0.0f) && A.alive == 0 &&
                        A.ragdoll_active == 1 && A.reserved_cover_id == -1)
                    {
                        LethalRagdoll106Observed = true;
                    }
                }
            }
            else
            {
                // 4. Allied Viet Minh Etiquette Audit (+/-18 deg / 400 cm cone & 120 cm doorway)
                if (A.alive)
                {
                    if (A.state_enum == P54_AI_STATE_YIELDING_DOORWAY)
                    {
                        ++AllyDoorwayYieldEvents;
                    }
                    const bool InCone = IsPointInPlayerCone(A.pos_cm, Player);
                    if (InCone)
                    {
                        AllyConeExposureSec[A.agent_id] += kDtSec;
                        MaxAllyConeExposureSec = std::max(MaxAllyConeExposureSec, AllyConeExposureSec[A.agent_id]);
                        AllyWasInCone[A.agent_id] = true;
                    }
                    else
                    {
                        if (AllyWasInCone[A.agent_id])
                        {
                            ++AllyConeEscapeEvents;
                            AllyWasInCone[A.agent_id] = false;
                        }
                        AllyConeExposureSec[A.agent_id] = 0.0f;
                    }
                }
            }
        }

        if (SuppressorsAlive > 0 && FlankersAlive > 0)
        {
            ++RoleSplitTicks;
        }
    }

    const double AvgTickMs = TotalTickMs / static_cast<double>(kTotalTicks);

    // =========================================================================
    // Final Hard Assertions (DoD Gate)
    // =========================================================================
    Check(DoubleBookedTicks == 0, "0 double-booked cover nodes across 6 enemies + 2 allies",
          "double_booked_ticks=" + std::to_string(DoubleBookedTicks));
    Check(CoverCooldownViolations == 0 && CoverPingPongDeadlocks == 0,
          "0 cover oscillation / cooldown violations (>= 2.5s)",
          "cooldown_viol=" + std::to_string(CoverCooldownViolations) +
          ", pingpong=" + std::to_string(CoverPingPongDeadlocks));
    Check(RoleSplitTicks >= 1900,
          "Fire-and-Maneuver role split (Suppressor + Flanker) sustained",
          "split_ticks=" + std::to_string(RoleSplitTicks) + "/2000");
    Check(WallhackDirectLosInBunker == 0,
          "0 psychic wallhack LOS hits through bunker concrete wall",
          "wallhack_ticks=" + std::to_string(WallhackDirectLosInBunker));
    Check(FirstDirectLosShotCount >= 3 && FirstShotAimbotViolations == 0 && MinFirstShotSpreadDeg >= 3.0f,
          "First-shot warning spread >= 3.0 deg on initial detection (zero aimbot)",
          "first_shots=" + std::to_string(FirstDirectLosShotCount) +
          ", min_first_spread=" + std::to_string(MinFirstShotSpreadDeg) +
          ", settled_spread=" + std::to_string(MinSettledSpreadDeg));

    for (std::size_t G = 0; G < GrenadeTests.size(); ++G)
    {
        const GrenadeTestRecord& GT = GrenadeTests[G];
        Check(GT.EvasionTriggered && GT.CalloutTriggered &&
              GT.ReactionDelaySec >= 0.30f && GT.ReactionDelaySec <= 0.40f + 1e-3f,
              "Grenade evasion triggered with human lag & <= 0.40s",
              "grenade#" + std::to_string(G + 1) +
              " triggered=" + std::to_string(GT.EvasionTriggered) +
              " callout=" + std::to_string(GT.CalloutTriggered) +
              " delay=" + std::to_string(GT.ReactionDelaySec) + "s");
    }

    Check(AllyConeEscapeEvents >= 2 && MaxAllyConeExposureSec <= 0.50f + 1e-3f,
          "Ally +/-18 deg / 400 cm muzzle cone avoidance (<= 0.50s)",
          "escapes=" + std::to_string(AllyConeEscapeEvents) +
          ", max_exposure=" + std::to_string(MaxAllyConeExposureSec) + "s");
    Check(AllyDoorwayYieldEvents >= 1,
          "Ally 120 cm doorway yield triggered cleanly",
          "doorway_yields=" + std::to_string(AllyDoorwayYieldEvents));
    Check(SuppressedPinnedObserved && SuppressedCalloutObserved,
          "Bullet whiz >= 60 suppression pins agent & emits callout");
    Check(NonLethalStaggerObserved && StaggerSuppressedFire,
          "Non-lethal Torso hit triggers hit_stagger_sec & suppresses return fire");
    Check(LethalRagdoll105Observed && LethalRagdoll106Observed,
          "Lethal hits trigger ragdoll_active=1, alive=0, impulse & cover release");
    Check(ReloadObserved, "Reload state observed during sustained combat");
    Check(PeekSideObserved, "Cover peek_side (-1/+1) active during cover peeking");
    Check(AvgTickMs < 0.50,
          "Performance average < 0.50 ms per tick",
          "avg_ms=" + std::to_string(AvgTickMs) + ", max_ms=" + std::to_string(MaxTickMs));

    p54_ai_destroy_world(World);

    // =========================================================================
    // Print Structured Telemetry Summary
    // =========================================================================
    std::printf("==============================================================================\n");
    std::printf("PROJECT: 54 — C-ABI TACTICAL AI KERNEL 2,000-TICK VERIFICATION HARNESS\n");
    std::printf("==============================================================================\n");
    std::printf("Scenario                  : Hill A1 Shot 1 (17 cover nodes, 120cm doorway)\n");
    std::printf("Squad Composition         : 6 French Union Enemies + 2 Viet Minh Allies\n");
    std::printf("Simulated Horizon         : %d ticks @ %.3fs = %.1fs\n", kTotalTicks, kDtSec, kTotalTicks * kDtSec);
    std::printf("------------------------------------------------------------------------------\n");
    std::printf("[CHECK 1] Cover Double-Booking Ticks   : %d / %d\n", DoubleBookedTicks, kTotalTicks);
    std::printf("          Cover Cooldown / Ping-Pong   : %d cooldown viol | %d deadlocks\n",
                CoverCooldownViolations, CoverPingPongDeadlocks);
    std::printf("[CHECK 2] Fire-and-Maneuver Split      : %d / %d ticks (Suppressor + Flanker)\n",
                RoleSplitTicks, kTotalTicks);
    std::printf("[CHECK 3] Anti-Aimbot Perception       : bunker_wallhacks=%d | first_shots=%d\n",
                WallhackDirectLosInBunker, FirstDirectLosShotCount);
    std::printf("          Initial -> Settled Spread    : %.2f deg -> %.2f deg (>= 3.0 deg OK)\n",
                MinFirstShotSpreadDeg, MinSettledSpreadDeg);
    std::printf("[CHECK 4] OF-37 Grenade Evasion        : #1=%.2fs (callout=%d) | #2=%.2fs (callout=%d)\n",
                GrenadeTests[0].ReactionDelaySec, GrenadeTests[0].CalloutTriggered ? 1 : 0,
                GrenadeTests[1].ReactionDelaySec, GrenadeTests[1].CalloutTriggered ? 1 : 0);
    std::printf("[CHECK 5] Friendly Barrel & Doorway    : cone_escapes=%d (max=%.2fs <= 0.50s) | door_yields=%d\n",
                AllyConeEscapeEvents, MaxAllyConeExposureSec, AllyDoorwayYieldEvents);
    std::printf("[CHECK 6] Suppression / Reload / Peek  : pinned=%d | callout=%d | reload=%d | peek=%d | grenade_ai=%d\n",
                SuppressedPinnedObserved ? 1 : 0, SuppressedCalloutObserved ? 1 : 0,
                ReloadObserved ? 1 : 0, PeekSideObserved ? 1 : 0, GrenadeThrowIntentObserved ? 1 : 0);
    std::printf("[CHECK 7] Hit Stagger & Ragdoll        : stagger=%d (fire_blocked=%d) | ragdoll_105=%d | ragdoll_106=%d\n",
                NonLethalStaggerObserved ? 1 : 0, StaggerSuppressedFire ? 1 : 0,
                LethalRagdoll105Observed ? 1 : 0, LethalRagdoll106Observed ? 1 : 0);
    std::printf("[CHECK 8] Runtime Performance          : avg=%.4f ms/tick | max=%.4f ms/tick (budget < 0.50 ms)\n",
                AvgTickMs, MaxTickMs);
    std::printf("==============================================================================\n");

    if (gFailures == 0)
    {
        std::printf("RESULT: 100%% PASS — ALL C-ABI TACTICAL AI INVARIANTS VERIFIED!\n");
        return 0;
    }

    std::printf("RESULT: FAIL (%d assertions failed)\n", gFailures);
    return 1;
}
