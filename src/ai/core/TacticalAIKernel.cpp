#include "TacticalAIKernel.h"

#include <cmath>

namespace Project54::AI
{
    namespace
    {
        [[nodiscard]] float ClampFloat(float Value, float MinVal, float MaxVal) noexcept
        {
            return std::max(MinVal, std::min(Value, MaxVal));
        }

        [[nodiscard]] bool PointInAABB(const Vec3& P, const Vec3& MinB, const Vec3& MaxB) noexcept
        {
            return P.X >= MinB.X && P.X <= MaxB.X &&
                   P.Y >= MinB.Y && P.Y <= MaxB.Y &&
                   P.Z >= MinB.Z && P.Z <= MaxB.Z;
        }

        void MoveAgentToward(TacticalAgent& Agent, const Vec3& Target, float SpeedCmPerSec, float DtSec) noexcept
        {
            const Vec3 Delta = Target - Agent.Pos;
            const float Dist = Delta.Length();
            if (Dist <= 1.0f || DtSec <= 0.0f)
            {
                Agent.Velocity = {0.0f, 0.0f, 0.0f};
                return;
            }

            const float Step = std::min(Dist, SpeedCmPerSec * DtSec);
            const Vec3 Dir = Delta / Dist;
            Agent.Pos += Dir * Step;
            Agent.Velocity = Dir * (Step / DtSec);
        }
    } // namespace

    // =========================================================================
    // Math Utilities
    // =========================================================================
    float WrapAngleDeg(float AngleDeg) noexcept
    {
        float Wrapped = std::fmod(AngleDeg + 180.0f, 360.0f);
        if (Wrapped < 0.0f)
        {
            Wrapped += 360.0f;
        }
        return Wrapped - 180.0f;
    }

    float YawDegFromDir2D(const Vec3& Dir) noexcept
    {
        if (Dir.Length2DSq() < 1e-6f)
        {
            return 0.0f;
        }
        return std::atan2(Dir.Y, Dir.X) * kRadToDeg;
    }

    float AngleBetween2DDeg(const Vec3& A, const Vec3& B) noexcept
    {
        const Vec3 NA = A.Normalized2D();
        const Vec3 NB = B.Normalized2D();
        const float DotVal = ClampFloat(Vec3::Dot2D(NA, NB), -1.0f, 1.0f);
        return std::acos(DotVal) * kRadToDeg;
    }

    // =========================================================================
    // Weapon AI Profiles (1:1 with design/gunplay/data/weapons-1954-hill-a1.json)
    // =========================================================================
    WeaponAIProfile WeaponAIProfile::MakeMosinM44()
    {
        WeaponAIProfile P;
        P.WeaponId = "WPN_MosinM44";
        P.OptimalRangeMinCm = 1400.0f;
        P.OptimalRangeMaxCm = 3500.0f;
        P.MaxEffectiveRangeCm = 4500.0f;
        P.AIHearingRadiusCm = 12000.0f;
        P.LoudnessDb = 164.0f;
        P.MuzzleFlashDetectMultiplier = 2.4f;
        P.NearMissSuppressionImpulse = 32.0f;
        P.WhizRadiusAICm = 180.0f;
        P.ReloadEmptySec = 3.60f;
        P.MinTimeBetweenShotsSec = 1.25f;
        P.MagCapacity = 5;
        P.BurstMinShots = 1;
        P.BurstMaxShots = 1;
        P.IsBoltAction = true;
        return P;
    }

    WeaponAIProfile WeaponAIProfile::MakeMAS36()
    {
        WeaponAIProfile P;
        P.WeaponId = "WPN_MAS36";
        P.OptimalRangeMinCm = 1400.0f;
        P.OptimalRangeMaxCm = 3500.0f;
        P.MaxEffectiveRangeCm = 4500.0f;
        P.AIHearingRadiusCm = 11500.0f;
        P.LoudnessDb = 162.0f;
        P.MuzzleFlashDetectMultiplier = 2.2f;
        P.NearMissSuppressionImpulse = 30.0f;
        P.WhizRadiusAICm = 180.0f;
        P.ReloadEmptySec = 3.45f;
        P.MinTimeBetweenShotsSec = 1.15f;
        P.MagCapacity = 5;
        P.BurstMinShots = 1;
        P.BurstMaxShots = 1;
        P.IsBoltAction = true;
        return P;
    }

    WeaponAIProfile WeaponAIProfile::MakeMAT49()
    {
        WeaponAIProfile P;
        P.WeaponId = "WPN_MAT49";
        P.OptimalRangeMinCm = 400.0f;
        P.OptimalRangeMaxCm = 1800.0f;
        P.MaxEffectiveRangeCm = 2800.0f;
        P.AIHearingRadiusCm = 8500.0f;
        P.LoudnessDb = 154.0f;
        P.MuzzleFlashDetectMultiplier = 1.6f;
        P.NearMissSuppressionImpulse = 22.0f;
        P.WhizRadiusAICm = 180.0f;
        P.ReloadEmptySec = 2.65f;
        P.MinTimeBetweenShotsSec = 0.10f;
        P.MagCapacity = 32;
        P.BurstMinShots = 3;
        P.BurstMaxShots = 6;
        P.IsBoltAction = false;
        return P;
    }

    WeaponAIProfile WeaponAIProfile::MakePPSh41()
    {
        WeaponAIProfile P;
        P.WeaponId = "WPN_PPSh41";
        P.OptimalRangeMinCm = 400.0f;
        P.OptimalRangeMaxCm = 2000.0f;
        P.MaxEffectiveRangeCm = 3000.0f;
        P.AIHearingRadiusCm = 9500.0f;
        P.LoudnessDb = 158.0f;
        P.MuzzleFlashDetectMultiplier = 2.0f;
        P.NearMissSuppressionImpulse = 25.0f;
        P.WhizRadiusAICm = 180.0f;
        P.ReloadEmptySec = 4.40f;
        P.MinTimeBetweenShotsSec = 0.0667f;
        P.MagCapacity = 71;
        P.BurstMinShots = 4;
        P.BurstMaxShots = 8;
        P.IsBoltAction = false;
        return P;
    }

    WeaponAIProfile WeaponAIProfile::MakeOF37()
    {
        WeaponAIProfile P;
        P.WeaponId = "WPN_OF37_ThuPhao";
        P.OptimalRangeMinCm = 600.0f;
        P.OptimalRangeMaxCm = 2200.0f;
        P.MaxEffectiveRangeCm = 2500.0f;
        P.AIHearingRadiusCm = 16000.0f;
        P.LoudnessDb = 178.0f;
        P.MuzzleFlashDetectMultiplier = 3.0f;
        P.NearMissSuppressionImpulse = 100.0f;
        P.WhizRadiusAICm = 800.0f;
        P.ReloadEmptySec = 1.15f;
        P.MinTimeBetweenShotsSec = 1.80f;
        P.MagCapacity = 2;
        P.BurstMinShots = 1;
        P.BurstMaxShots = 1;
        P.IsBoltAction = false;
        return P;
    }

    WeaponAIProfile WeaponAIProfile::MakeStenMkII()
    {
        WeaponAIProfile P;
        P.WeaponId = "WPN_StenMkII";
        P.OptimalRangeMinCm = 350.0f;
        P.OptimalRangeMaxCm = 1650.0f;
        P.MaxEffectiveRangeCm = 2600.0f;
        P.AIHearingRadiusCm = 8200.0f;
        P.LoudnessDb = 153.0f;
        P.MuzzleFlashDetectMultiplier = 1.5f;
        P.NearMissSuppressionImpulse = 20.0f;
        P.WhizRadiusAICm = 180.0f;
        P.ReloadEmptySec = 2.85f;
        P.MinTimeBetweenShotsSec = 0.12f;
        P.MagCapacity = 32;
        P.BurstMinShots = 3;
        P.BurstMaxShots = 5;
        P.IsBoltAction = false;
        return P;
    }

    WeaponAIProfile WeaponAIProfile::MakeFM2429LMG()
    {
        WeaponAIProfile P;
        P.WeaponId = "WPN_FM2429_LMG";
        P.OptimalRangeMinCm = 1000.0f;
        P.OptimalRangeMaxCm = 3200.0f;
        P.MaxEffectiveRangeCm = 4500.0f;
        P.AIHearingRadiusCm = 13500.0f;
        P.LoudnessDb = 165.0f;
        P.MuzzleFlashDetectMultiplier = 2.5f;
        P.NearMissSuppressionImpulse = 38.0f;
        P.WhizRadiusAICm = 220.0f;
        P.ReloadEmptySec = 4.10f;
        P.MinTimeBetweenShotsSec = 0.12f;
        P.MagCapacity = 25;
        P.BurstMinShots = 4;
        P.BurstMaxShots = 7;
        P.IsBoltAction = false;
        return P;
    }

    WeaponAIProfile WeaponAIProfile::MakeRubyPistol()
    {
        WeaponAIProfile P;
        P.WeaponId = "WPN_RubyPistol";
        P.OptimalRangeMinCm = 200.0f;
        P.OptimalRangeMaxCm = 1100.0f;
        P.MaxEffectiveRangeCm = 1800.0f;
        P.AIHearingRadiusCm = 6500.0f;
        P.LoudnessDb = 148.0f;
        P.MuzzleFlashDetectMultiplier = 1.3f;
        P.NearMissSuppressionImpulse = 14.0f;
        P.WhizRadiusAICm = 150.0f;
        P.ReloadEmptySec = 2.35f;
        P.MinTimeBetweenShotsSec = 0.1875f;
        P.MagCapacity = 9;
        P.BurstMinShots = 2;
        P.BurstMaxShots = 3;
        P.IsBoltAction = false;
        return P;
    }

    WeaponAIProfile WeaponAIProfile::MakeBomBaCang()
    {
        WeaponAIProfile P;
        P.WeaponId = "WPN_BomBaCang";
        P.OptimalRangeMinCm = 120.0f;
        P.OptimalRangeMaxCm = 300.0f;
        P.MaxEffectiveRangeCm = 450.0f;
        P.AIHearingRadiusCm = 22000.0f;
        P.LoudnessDb = 188.0f;
        P.MuzzleFlashDetectMultiplier = 3.5f;
        P.NearMissSuppressionImpulse = 100.0f;
        P.WhizRadiusAICm = 1200.0f;
        P.ReloadEmptySec = 1.60f;
        P.MinTimeBetweenShotsSec = 1.60f;
        P.MagCapacity = 1;
        P.BurstMinShots = 1;
        P.BurstMaxShots = 1;
        P.IsBoltAction = false;
        return P;
    }

    // =========================================================================
    // TacticalWorld — 3D Ray-AABB LOS, Lighting Zones & Auto Doorway Extraction
    // =========================================================================
    bool TacticalWorld::SegmentIntersectsAABB(
        const Vec3& Start,
        const Vec3& End,
        const Vec3& BoxMin,
        const Vec3& BoxMax) const noexcept
    {
        const Vec3 Dir = End - Start;
        float TMin = 0.0f;
        float TMax = 1.0f;

        const auto CheckSlab = [&](float OriginComp, float DirComp, float MinComp, float MaxComp) -> bool
        {
            if (std::fabs(DirComp) < 1e-6f)
            {
                return (OriginComp >= MinComp && OriginComp <= MaxComp);
            }
            const float InvD = 1.0f / DirComp;
            float T1 = (MinComp - OriginComp) * InvD;
            float T2 = (MaxComp - OriginComp) * InvD;
            if (T1 > T2)
            {
                std::swap(T1, T2);
            }
            TMin = std::max(TMin, T1);
            TMax = std::min(TMax, T2);
            return TMin <= TMax;
        };

        if (!CheckSlab(Start.X, Dir.X, BoxMin.X, BoxMax.X)) return false;
        if (!CheckSlab(Start.Y, Dir.Y, BoxMin.Y, BoxMax.Y)) return false;
        if (!CheckSlab(Start.Z, Dir.Z, BoxMin.Z, BoxMax.Z)) return false;

        // Avoid false self-occlusion right at endpoints
        return TMax >= 0.01f && TMin <= 0.99f;
    }

    bool TacticalWorld::HasVisualLOS(const Vec3& FromPos, const Vec3& ToPos) const noexcept
    {
        for (const OccluderBox& Box : Occluders)
        {
            if (!Box.BlocksVision)
            {
                continue;
            }
            if (SegmentIntersectsAABB(FromPos, ToPos, Box.Min, Box.Max))
            {
                return false;
            }
        }
        return true;
    }

    float TacticalWorld::GetTargetEV100At(const Vec3& Pos, bool* OutIsDarkInterior) const noexcept
    {
        float BestEV = 0.0f;
        bool Found = false;
        bool DarkInterior = false;

        // Prefer dark interior zones over overlapping exterior zones (exact UE5 PostProcess priority)
        for (const LightingZone& Zone : LightingZones)
        {
            if (PointInAABB(Pos, Zone.BoundsMin, Zone.BoundsMax))
            {
                if (!Found || Zone.IsDarkInterior)
                {
                    BestEV = Zone.TargetEV100;
                    DarkInterior = Zone.IsDarkInterior;
                    Found = true;
                    if (Zone.IsDarkInterior)
                    {
                        break;
                    }
                }
            }
        }

        if (OutIsDarkInterior != nullptr)
        {
            *OutIsDarkInterior = DarkInterior;
        }
        return BestEV;
    }

    const CoverNode* TacticalWorld::FindCoverById(const std::string& CoverId) const noexcept
    {
        for (const CoverNode& Node : CoverNodes)
        {
            if (Node.Id == CoverId)
            {
                return &Node;
            }
        }
        return nullptr;
    }

    bool TacticalWorld::IsWallBreached(const std::string& WallId) const noexcept
    {
        if (WallId.empty())
        {
            return true;
        }
        for (const std::string& BreachedId : BreachedWallIds)
        {
            if (BreachedId == WallId)
            {
                return true;
            }
        }
        return false;
    }

    bool TacticalWorld::IsCoverUnlockedByBreach(const CoverNode& Node) const noexcept
    {
        if (Node.RequiredBreachWallId.empty())
        {
            return true;
        }
        return IsWallBreached(Node.RequiredBreachWallId);
    }

    bool TacticalWorld::BreachWall(const std::string& WallId, Vec3* OutBreachCenter, float* OutBreachWidthCm)
    {
        if (WallId.empty())
        {
            return false;
        }

        for (OccluderBox& Box : Occluders)
        {
            if (Box.Id != WallId)
            {
                continue;
            }
            if (!Box.IsBreachable && Box.Role != "breachable_brick_wall")
            {
                return false;
            }

            const Vec3 Center{
                0.5f * (Box.Min.X + Box.Max.X),
                0.5f * (Box.Min.Y + Box.Max.Y),
                Box.Min.Z
            };
            const float SizeX = Box.Max.X - Box.Min.X;
            const float SizeY = Box.Max.Y - Box.Min.Y;
            const float BreachWidth = std::max(SizeX, SizeY);

            if (OutBreachCenter != nullptr)
            {
                *OutBreachCenter = Center;
            }
            if (OutBreachWidthCm != nullptr)
            {
                *OutBreachWidthCm = BreachWidth;
            }

            if (Box.IsBreached)
            {
                return true;
            }

            Box.IsBreached = true;
            Box.BlocksVision = false;
            Box.BlocksBullets = false;

            if (!IsWallBreached(WallId))
            {
                BreachedWallIds.push_back(WallId);
            }

            // Register newly opened 125cm breach portal into Doorways so NavMesh & friendly anti-jam track it
            bool AlreadyRegistered = false;
            for (const DoorwayPortal& Existing : Doorways)
            {
                if (Existing.Id == WallId ||
                    (std::fabs(Existing.Center.Z - Center.Z) < 120.0f && Vec3::Dist2D(Existing.Center, Center) < 50.0f))
                {
                    AlreadyRegistered = true;
                    break;
                }
            }

            if (!AlreadyRegistered)
            {
                DoorwayPortal BreachPortal;
                BreachPortal.Id = WallId;
                BreachPortal.Center = Center;
                BreachPortal.Normal2D = (SizeX <= SizeY) ? Vec3{1.0f, 0.0f, 0.0f} : Vec3{0.0f, 1.0f, 0.0f};
                BreachPortal.WidthCm = BreachWidth;
                BreachPortal.HeightCm = Box.Max.Z - Box.Min.Z;
                BreachPortal.Act = Box.Act;
                BreachPortal.IsBreachOpening = true;
                Doorways.push_back(BreachPortal);
            }
            return true;
        }
        return false;
    }

    void TacticalWorld::AutoDetectDoorwaysFromOccluders()
    {
        Doorways.clear();

        auto IsHighWall = [](const OccluderBox& Box) -> bool
        {
            return Box.Role.rfind("high_cover_", 0) == 0 &&
                   (Box.Max.Z - Box.Min.Z) >= 200.0f;
        };

        auto IsGapBlockedBySillOrUnbreachedWall = [&](const Vec3& GapCenter, float GapZMid) -> bool
        {
            for (const OccluderBox& Obj : Occluders)
            {
                const bool IsUnbreachedPanel = (Obj.IsBreachable || Obj.Role == "breachable_brick_wall") && !Obj.IsBreached;
                const bool IsWindowSill = Obj.Role.rfind("low_cover", 0) == 0;
                if (!IsUnbreachedPanel && !IsWindowSill)
                {
                    continue;
                }
                if (GapCenter.X >= Obj.Min.X - 8.0f && GapCenter.X <= Obj.Max.X + 8.0f &&
                    GapCenter.Y >= Obj.Min.Y - 8.0f && GapCenter.Y <= Obj.Max.Y + 8.0f &&
                    GapZMid >= Obj.Min.Z - 10.0f && GapZMid <= Obj.Max.Z + 140.0f)
                {
                    return true;
                }
            }
            return false;
        };

        std::uint32_t DoorIndex = 1;
        for (std::size_t I = 0; I < Occluders.size(); ++I)
        {
            const OccluderBox& A = Occluders[I];
            if (!IsHighWall(A)) continue;

            const float ASizeX = A.Max.X - A.Min.X;
            const float ASizeY = A.Max.Y - A.Min.Y;
            const float ACenterX = 0.5f * (A.Min.X + A.Max.X);
            const float ACenterY = 0.5f * (A.Min.Y + A.Max.Y);

            for (std::size_t J = I + 1; J < Occluders.size(); ++J)
            {
                const OccluderBox& B = Occluders[J];
                if (!IsHighWall(B) || A.Act != B.Act) continue;

                const float OverlapZ = std::min(A.Max.Z, B.Max.Z) - std::max(A.Min.Z, B.Min.Z);
                if (OverlapZ < 180.0f) continue;

                const float BSizeX = B.Max.X - B.Min.X;
                const float BSizeY = B.Max.Y - B.Min.Y;
                const float BCenterX = 0.5f * (B.Min.X + B.Max.X);
                const float BCenterY = 0.5f * (B.Min.Y + B.Max.Y);
                const float GapZMid = 0.5f * (std::max(A.Min.Z, B.Min.Z) + std::min(A.Max.Z, B.Max.Z));

                std::optional<DoorwayPortal> Candidate;

                // Walls collinear in X (running along Y; portal passage along X)
                if (ASizeX <= 80.0f && BSizeX <= 80.0f && std::fabs(ACenterX - BCenterX) <= 5.0f)
                {
                    const float GapY = (A.Max.Y < B.Min.Y) ? (B.Min.Y - A.Max.Y)
                                     : (B.Max.Y < A.Min.Y) ? (A.Min.Y - B.Max.Y)
                                                           : -1.0f;
                    if (GapY >= TacticalAIConstants::DoorwayMinWidthCm &&
                        GapY <= TacticalAIConstants::DoorwayMaxWidthCm)
                    {
                        const float MidY = (A.Max.Y < B.Min.Y) ? 0.5f * (A.Max.Y + B.Min.Y)
                                                               : 0.5f * (B.Max.Y + A.Min.Y);
                        const Vec3 Center{0.5f * (ACenterX + BCenterX), MidY, std::min(A.Min.Z, B.Min.Z)};
                        if (!IsGapBlockedBySillOrUnbreachedWall(Center, GapZMid))
                        {
                            DoorwayPortal Portal;
                            Portal.Id = "DOOR_" + std::to_string(DoorIndex);
                            Portal.Center = Center;
                            Portal.Normal2D = {1.0f, 0.0f, 0.0f};
                            Portal.WidthCm = GapY;
                            Portal.HeightCm = 230.0f;
                            Portal.Act = A.Act;
                            Candidate = Portal;
                        }
                    }
                }
                // Walls collinear in Y (running along X; portal passage along Y)
                else if (ASizeY <= 80.0f && BSizeY <= 80.0f && std::fabs(ACenterY - BCenterY) <= 5.0f)
                {
                    const float GapX = (A.Max.X < B.Min.X) ? (B.Min.X - A.Max.X)
                                     : (B.Max.X < A.Min.X) ? (A.Min.X - B.Max.X)
                                                           : -1.0f;
                    if (GapX >= TacticalAIConstants::DoorwayMinWidthCm &&
                        GapX <= TacticalAIConstants::DoorwayMaxWidthCm)
                    {
                        const float MidX = (A.Max.X < B.Min.X) ? 0.5f * (A.Max.X + B.Min.X)
                                                               : 0.5f * (B.Max.X + A.Min.X);
                        const Vec3 Center{MidX, 0.5f * (ACenterY + BCenterY), std::min(A.Min.Z, B.Min.Z)};
                        if (!IsGapBlockedBySillOrUnbreachedWall(Center, GapZMid))
                        {
                            DoorwayPortal Portal;
                            Portal.Id = "DOOR_" + std::to_string(DoorIndex);
                            Portal.Center = Center;
                            Portal.Normal2D = {0.0f, 1.0f, 0.0f};
                            Portal.WidthCm = GapX;
                            Portal.HeightCm = 230.0f;
                            Portal.Act = A.Act;
                            Candidate = Portal;
                        }
                    }
                }

                if (Candidate.has_value())
                {
                    bool Duplicate = false;
                    for (const DoorwayPortal& Existing : Doorways)
                    {
                        if (std::fabs(Existing.Center.Z - Candidate->Center.Z) < 120.0f &&
                            Vec3::Dist2D(Existing.Center, Candidate->Center) < 50.0f)
                        {
                            Duplicate = true;
                            break;
                        }
                    }
                    if (!Duplicate)
                    {
                        Doorways.push_back(*Candidate);
                        ++DoorIndex;
                    }
                }
            }
        }
    }

    // =========================================================================
    // TargetMemory & TacticalAgent Helpers
    // =========================================================================
    Vec3 TargetMemory::GetBoundedSuppressTarget(float NowSec) const noexcept
    {
        if (HasDirectLOS || !HasValidLKP)
        {
            return LastKnownPos;
        }

        // Strict anti-wallhack extrapolation: bounded <= 0.60s and <= 150 cm along last seen vector
        const float Elapsed = ClampFloat(NowSec - LastSeenTimeSec, 0.0f, TacticalAIConstants::LKPMaxExtrapolationSec);
        Vec3 Drift = LastKnownVelocity * Elapsed;
        const float DriftLen = Drift.Length();
        if (DriftLen > TacticalAIConstants::LKPMaxExtrapolationCm)
        {
            Drift = Drift * (TacticalAIConstants::LKPMaxExtrapolationCm / DriftLen);
        }
        return LastKnownPos + Drift;
    }

    float TacticalAgent::GetEyeHeightCm() const noexcept
    {
        switch (Stance)
        {
        case EStance::Standing:  return 165.0f;
        case EStance::Crouching: return 105.0f;
        case EStance::Prone:     return 32.0f;
        }
        return 165.0f;
    }

    // =========================================================================
    // Subsystem 1: Humanized Visual & Acoustic Perception (Zero Aimbot)
    // =========================================================================
    PerceptionConeResult HumanizedPerception::EvaluateVisualCone(
        const Vec3& ObserverEyePos,
        float ObserverFacingDeg,
        const Vec3& TargetPos) noexcept
    {
        PerceptionConeResult Result;
        const Vec3 ToTarget = TargetPos - ObserverEyePos;
        Result.DistanceCm = ToTarget.Length();

        if (Result.DistanceCm < 1.0f)
        {
            Result.Zone = EPerceptionZone::Focus55Deg;
            Result.AngleDeg = 0.0f;
            return Result;
        }

        if (Result.DistanceCm > TacticalAIConstants::MaxVisualRangeCm)
        {
            Result.Zone = EPerceptionZone::OutsideCone;
            Result.AngleDeg = 180.0f;
            return Result;
        }

        const Vec3 FacingDir = Vec3::FromYawDeg(ObserverFacingDeg);
        Result.AngleDeg = AngleBetween2DDeg(FacingDir, ToTarget);

        if (Result.AngleDeg <= TacticalAIConstants::FocusConeHalfAngleDeg)
        {
            Result.Zone = EPerceptionZone::Focus55Deg;
        }
        else if (Result.AngleDeg <= TacticalAIConstants::PeripheralConeHalfAngleDeg)
        {
            Result.Zone = EPerceptionZone::Peripheral120Deg;
        }
        else
        {
            Result.Zone = EPerceptionZone::OutsideCone;
        }
        return Result;
    }

    float HumanizedPerception::ComputeDetectionTimeMultiplier(
        float TargetEV100,
        bool IsDarkInterior,
        EStance TargetStance,
        bool TargetFiringMuzzleFlash,
        float MuzzleFlashMultiplier) noexcept
    {
        // Firing a muzzle flash overrides stealth darkness with instantaneous flash lock
        if (TargetFiringMuzzleFlash)
        {
            return ClampFloat(1.0f / std::max(MuzzleFlashMultiplier, 1.0f), 0.15f, 0.55f);
        }

        float StanceFactor = 1.0f;
        if (TargetStance == EStance::Crouching)
        {
            StanceFactor = TacticalAIConstants::CrouchDetectionMultiplier;
        }
        else if (TargetStance == EStance::Prone)
        {
            StanceFactor = 1.75f;
        }

        float LightFactor = 1.0f;
        if (IsDarkInterior || TargetEV100 <= -1.5f)
        {
            LightFactor = TacticalAIConstants::DarkInteriorDetectionMultiplier;
        }
        else if (TargetEV100 >= 2.5f)
        {
            LightFactor = TacticalAIConstants::BrightFlareDetectionMultiplier;
        }

        // Prone or Dark Interior hits >= 2.2x slower detection ceiling
        if (TargetStance == EStance::Prone && (IsDarkInterior || TargetEV100 <= -1.0f))
        {
            return std::max(StanceFactor * LightFactor, TacticalAIConstants::ProneDarkDetectionMultiplier);
        }

        return ClampFloat(StanceFactor * LightFactor, 0.70f, 2.85f);
    }

    void HumanizedPerception::UpdateVisualPerception(
        TacticalAgent& Agent,
        const Vec3& TargetPos,
        const Vec3& TargetVelocity,
        EStance TargetStance,
        bool TargetFiringMuzzleFlash,
        const WeaponAIProfile& TargetWeapon,
        const TacticalWorld& World,
        float DtSec,
        float NowSec) noexcept
    {
        const Vec3 ObserverEye = Agent.GetEyePos();
        const float TargetEyeOffset = (TargetStance == EStance::Standing) ? 160.0f
                                    : (TargetStance == EStance::Crouching) ? 105.0f
                                                                           : 32.0f;
        const Vec3 TargetVisPoint = {TargetPos.X, TargetPos.Y, TargetPos.Z + TargetEyeOffset};

        const PerceptionConeResult Cone = EvaluateVisualCone(ObserverEye, Agent.FacingDeg, TargetVisPoint);
        const bool HasClearLOS = (Cone.Zone != EPerceptionZone::OutsideCone) &&
                                 World.HasVisualLOS(ObserverEye, TargetVisPoint);

        if (!HasClearLOS)
        {
            // ZERO PSYCHIC WALLHACK: Never update LastKnownPos when LOS is blocked!
            Agent.Memory.HasDirectLOS = false;
            Agent.Memory.Awareness = std::max(0.0f, Agent.Memory.Awareness - 0.22f * DtSec);
            if (Agent.Memory.HasValidLKP &&
                (NowSec - Agent.Memory.LastSeenTimeSec) > TacticalAIConstants::MemoryExpirationSec)
            {
                Agent.Memory.TargetLocked = false;
                Agent.Memory.HasValidLKP = false;
                Agent.Memory.AcquisitionShotsFired = 0;
            }
            return;
        }

        const float DistRatio = ClampFloat(Cone.DistanceCm / TacticalAIConstants::MaxVisualRangeCm, 0.0f, 1.0f);
        const float BaseReactionSec = (Cone.Zone == EPerceptionZone::Focus55Deg)
            ? (TacticalAIConstants::FocusReactionMinSec +
               DistRatio * (TacticalAIConstants::FocusReactionMaxSec - TacticalAIConstants::FocusReactionMinSec))
            : (TacticalAIConstants::PeripheralReactionMinSec +
               DistRatio * (TacticalAIConstants::PeripheralReactionMaxSec - TacticalAIConstants::PeripheralReactionMinSec));

        bool IsDarkInterior = false;
        const float TargetEV = World.GetTargetEV100At(TargetPos, &IsDarkInterior);
        const float DetectMult = ComputeDetectionTimeMultiplier(
            TargetEV,
            IsDarkInterior,
            TargetStance,
            TargetFiringMuzzleFlash,
            TargetWeapon.MuzzleFlashDetectMultiplier);

        const float EffectiveReactionSec = std::max(0.05f, BaseReactionSec * DetectMult);

        if (TargetFiringMuzzleFlash)
        {
            // Visible muzzle flash gives instant sight + sound lock
            Agent.Memory.Awareness = 1.0f;
        }
        else
        {
            Agent.Memory.Awareness = ClampFloat(Agent.Memory.Awareness + (DtSec / EffectiveReactionSec), 0.0f, 1.0f);
        }

        Agent.Memory.HasDirectLOS = true;
        if (Agent.Memory.Awareness >= 1.0f)
        {
            if (!Agent.Memory.TargetLocked)
            {
                Agent.Memory.TargetLocked = true;
                Agent.Memory.FirstLockTimeSec = NowSec;
                Agent.Memory.AcquisitionShotsFired = 0;
            }
            Agent.Memory.LastKnownPos = TargetPos;
            Agent.Memory.LastKnownVelocity = TargetVelocity;
            Agent.Memory.LastSeenTimeSec = NowSec;
            Agent.Memory.HasValidLKP = true;
            Agent.Memory.IsAudioOnlyLKP = false;
        }
    }

    bool HumanizedPerception::ProcessWeaponFiredStimulus(
        TacticalAgent& Agent,
        const WeaponAIProfile& FiredWeapon,
        const Vec3& MuzzlePos,
        const TacticalWorld& World,
        float NowSec) noexcept
    {
        const float DistCm = Vec3::Dist(Agent.Pos, MuzzlePos);
        if (DistCm > FiredWeapon.AIHearingRadiusCm)
        {
            return false;
        }

        const bool VisibleMuzzleFlash = World.HasVisualLOS(Agent.GetEyePos(), MuzzlePos);
        if (VisibleMuzzleFlash)
        {
            if (!Agent.Memory.TargetLocked)
            {
                Agent.Memory.FirstLockTimeSec = NowSec;
                Agent.Memory.AcquisitionShotsFired = 0;
            }
            Agent.Memory.TargetLocked = true;
            Agent.Memory.HasDirectLOS = true;
            Agent.Memory.Awareness = 1.0f;
            Agent.Memory.LastKnownPos = MuzzlePos;
            Agent.Memory.LastSeenTimeSec = NowSec;
            Agent.Memory.HasValidLKP = true;
            Agent.Memory.IsAudioOnlyLKP = false;
        }
        else
        {
            // Audible gunshot behind brick/trench wall -> updates LKP bearing ONLY, never grants LOS!
            Agent.Memory.HasDirectLOS = false;
            Agent.Memory.LastKnownPos = MuzzlePos;
            Agent.Memory.LastKnownVelocity = {0.0f, 0.0f, 0.0f};
            Agent.Memory.LastSeenTimeSec = NowSec;
            Agent.Memory.HasValidLKP = true;
            Agent.Memory.IsAudioOnlyLKP = true;
            Agent.Memory.Awareness = std::max(Agent.Memory.Awareness, 0.65f);
        }

        // Orient toward gunshot bearing
        Agent.FacingDeg = YawDegFromDir2D(MuzzlePos - Agent.Pos);
        return true;
    }

    float HumanizedPerception::ComputeAimSpreadDeg(const TacticalAgent& Agent, float NowSec) noexcept
    {
        if (Agent.IsPinned())
        {
            return TacticalAIConstants::PinnedBlindFireSpreadDeg;
        }

        if (!Agent.Memory.HasDirectLOS)
        {
            return TacticalAIConstants::LKPSuppressSpreadDeg;
        }

        const float TimeSinceLock = NowSec - Agent.Memory.FirstLockTimeSec;
        if (Agent.Memory.AcquisitionShotsFired < TacticalAIConstants::InitialWarningBurstShots ||
            TimeSinceLock < TacticalAIConstants::InitialWarningWindowSec)
        {
            // Signature Bodycam first-shot near-miss warning terror (+/- 3.5 deg)
            return TacticalAIConstants::InitialAcquisitionSpreadDeg;
        }

        // Tightens cleanly from +/- 3.5 deg down to +/- 1.0 deg over shots 2..4
        const float SettledAlpha = ClampFloat(
            static_cast<float>(Agent.Memory.AcquisitionShotsFired - TacticalAIConstants::InitialWarningBurstShots + 1) / 3.0f,
            0.0f,
            1.0f);
        return TacticalAIConstants::InitialAcquisitionSpreadDeg +
               SettledAlpha * (TacticalAIConstants::SustainedCombatSpreadDeg - TacticalAIConstants::InitialAcquisitionSpreadDeg);
    }

    // =========================================================================
    // Subsystem 2: Squad Blackboard (Exclusive Reservations & Cooldowns)
    // =========================================================================
    bool SquadBlackboard::IsCoverReserved(const std::string& CoverId) const noexcept
    {
        return CoverToAgent.find(CoverId) != CoverToAgent.end();
    }

    bool SquadBlackboard::IsCoverReservedByOther(const std::string& CoverId, const std::string& AgentId) const noexcept
    {
        const auto It = CoverToAgent.find(CoverId);
        return It != CoverToAgent.end() && It->second != AgentId;
    }

    std::optional<std::string> SquadBlackboard::GetReservedCoverForAgent(const std::string& AgentId) const
    {
        const auto It = AgentToCover.find(AgentId);
        if (It == AgentToCover.end())
        {
            return std::nullopt;
        }
        return It->second;
    }

    float SquadBlackboard::GetTimeSinceLastCoverSwitch(const std::string& AgentId, float NowSec) const noexcept
    {
        const auto It = AgentLastSwitchTimeSec.find(AgentId);
        if (It == AgentLastSwitchTimeSec.end())
        {
            return std::numeric_limits<float>::infinity();
        }
        return NowSec - It->second;
    }

    bool SquadBlackboard::CanSwitchCover(const std::string& AgentId, float NowSec, bool IsLifeSafetyEmergency) const noexcept
    {
        if (IsLifeSafetyEmergency)
        {
            return true;
        }
        // If agent currently has no cover reservation, allow immediate initial assignment
        if (AgentToCover.find(AgentId) == AgentToCover.end())
        {
            return true;
        }
        return GetTimeSinceLastCoverSwitch(AgentId, NowSec) >= TacticalAIConstants::CoverSwitchCooldownSec;
    }

    bool SquadBlackboard::IsCoverInRecentTaboo(
        const std::string& AgentId,
        const std::string& CoverId,
        float NowSec) const noexcept
    {
        const auto It = AgentRecentTaboo.find(AgentId);
        if (It == AgentRecentTaboo.end())
        {
            return false;
        }
        return It->second.PreviousCoverId == CoverId &&
               (NowSec - It->second.VacatedTimeSec) < TacticalAIConstants::PreviousCoverTabooSec;
    }

    bool SquadBlackboard::TryReserveCover(
        const std::string& AgentId,
        const std::string& CoverId,
        float NowSec,
        bool IsLifeSafetyEmergency)
    {
        if (CoverId.empty())
        {
            return false;
        }

        // Strict exclusive reservation: never allow two soldiers on one sandbag
        if (IsCoverReservedByOther(CoverId, AgentId))
        {
            return false;
        }

        const auto CurrentIt = AgentToCover.find(AgentId);
        if (CurrentIt != AgentToCover.end())
        {
            if (CurrentIt->second == CoverId)
            {
                return true;
            }
            if (!CanSwitchCover(AgentId, NowSec, IsLifeSafetyEmergency))
            {
                return false;
            }
            AgentRecentTaboo[AgentId] = RecentCoverTaboo{CurrentIt->second, NowSec};
            CoverToAgent.erase(CurrentIt->second);
        }

        CoverToAgent[CoverId] = AgentId;
        AgentToCover[AgentId] = CoverId;
        AgentLastSwitchTimeSec[AgentId] = NowSec;
        return true;
    }

    void SquadBlackboard::ReleaseCoverForAgent(const std::string& AgentId)
    {
        const auto It = AgentToCover.find(AgentId);
        if (It != AgentToCover.end())
        {
            CoverToAgent.erase(It->second);
            AgentToCover.erase(It);
        }
    }

    void SquadBlackboard::RegisterGrenade(const ActiveGrenadeThreat& Grenade)
    {
        ActiveGrenades.push_back(Grenade);
    }

    void SquadBlackboard::TickGrenades(float DtSec)
    {
        for (ActiveGrenadeThreat& G : ActiveGrenades)
        {
            if (!G.Detonated)
            {
                G.FuseRemainingSec -= DtSec;
                if (G.FuseRemainingSec <= 0.0f)
                {
                    G.Detonated = true;
                }
            }
        }
    }

    void SquadBlackboard::TickGrenadesAtTime(float DtSec, float NowSec)
    {
        if (NowSec > LastGrenadeTickTimeSec)
        {
            LastGrenadeTickTimeSec = NowSec;
            TickGrenades(DtSec);
        }
    }

    bool SquadBlackboard::TryEmitCallout(
        const CalloutEvent& Event,
        float MinSpeakerCooldownSec,
        std::vector<CalloutEvent>& OutLog)
    {
        const std::string CalloutKey = Event.SpeakerId + "|" +
            (!Event.AudioLocId.empty() ? Event.AudioLocId : Event.TelegraphId);

        if (!Event.IsCriticalTelegraph)
        {
            // Enforce full per-callout cooldown (e.g. 4.0s) for repeating the same bark
            const auto KeyIt = SpeakerCalloutKeyLastTimeSec.find(CalloutKey);
            if (KeyIt != SpeakerCalloutKeyLastTimeSec.end() &&
                (Event.TimestampSec - KeyIt->second) < MinSpeakerCooldownSec)
            {
                return false;
            }

            // Enforce minimum inter-utterance gap (0.5s) across different tactical state barks
            // so urgent state shifts (Suppressed / Reloading) are never starved by routine fire barks
            const float InterUtteranceGapSec = std::min(0.50f, MinSpeakerCooldownSec);
            const auto SpkIt = SpeakerLastCalloutTimeSec.find(Event.SpeakerId);
            if (SpkIt != SpeakerLastCalloutTimeSec.end() &&
                (Event.TimestampSec - SpkIt->second) < InterUtteranceGapSec)
            {
                return false;
            }
        }

        SpeakerLastCalloutTimeSec[Event.SpeakerId] = Event.TimestampSec;
        SpeakerCalloutKeyLastTimeSec[CalloutKey] = Event.TimestampSec;
        OutLog.push_back(Event);
        return true;
    }

    std::size_t SquadBlackboard::CountDuplicateReservations() const noexcept
    {
        std::unordered_map<std::string, std::size_t> CoverCounts;
        for (const auto& Pair : AgentToCover)
        {
            ++CoverCounts[Pair.second];
        }
        std::size_t Duplicates = 0;
        for (const auto& Pair : CoverCounts)
        {
            if (Pair.second > 1)
            {
                Duplicates += (Pair.second - 1);
            }
        }
        return Duplicates;
    }

    // =========================================================================
    // Subsystem 3: Friendly Safety Avoidance (Player Muzzle & Doorway Etiquette)
    // =========================================================================
    bool FriendlySafetyAvoidance::IsPointInPlayerMuzzleCone(
        const Vec3& Point,
        const PlayerMuzzleState& PlayerMuzzle,
        float HalfAngleDeg,
        float RangeCm) noexcept
    {
        const Vec3 ToPoint = Point - PlayerMuzzle.Position;
        const float Dist2D = ToPoint.Length2D();
        if (Dist2D < 1.0f || Dist2D > RangeCm)
        {
            return false;
        }

        // Ignore actors on drastically different vertical floors (> 220 cm apart)
        if (std::fabs(ToPoint.Z) > 220.0f)
        {
            return false;
        }

        const float AngleDeg = AngleBetween2DDeg(PlayerMuzzle.AimForward2D, ToPoint);
        return AngleDeg <= HalfAngleDeg;
    }

    Vec3 FriendlySafetyAvoidance::ComputeBarrelAvoidanceSteering(
        const Vec3& AgentPos,
        const PlayerMuzzleState& PlayerMuzzle) noexcept
    {
        const Vec3 Fwd = PlayerMuzzle.AimForward2D.Normalized2D();
        const Vec3 Right = {-Fwd.Y, Fwd.X, 0.0f}; // +90 deg lateral normal
        const Vec3 ToAgent = AgentPos - PlayerMuzzle.Position;
        const float LateralProj = Vec3::Dot2D(ToAgent, Right);
        const float SideSign = (LateralProj >= 0.0f) ? 1.0f : -1.0f;

        // Lateral escape + slight rear bias to clear +/- 18 deg cone rapidly (< 0.25s)
        const Vec3 EscapeDir = (Right * SideSign * 0.92f - Fwd * 0.38f).Normalized2D();
        return EscapeDir;
    }

    bool FriendlySafetyAvoidance::IsPointNearDoorwayHoldZone(
        const Vec3& Point,
        const TacticalWorld& World,
        float ExclusionRadiusCm,
        std::string* OutDoorwayId) noexcept
    {
        for (const DoorwayPortal& Door : World.Doorways)
        {
            if (std::fabs(Point.Z - Door.Center.Z) > 180.0f)
            {
                continue;
            }
            if (Vec3::Dist2D(Point, Door.Center) <= ExclusionRadiusCm)
            {
                if (OutDoorwayId != nullptr)
                {
                    *OutDoorwayId = Door.Id;
                }
                return true;
            }
        }
        return false;
    }

    bool FriendlySafetyAvoidance::IsPointInsideDoorwayCorridor(
        const Vec3& Point,
        const TacticalWorld& World,
        std::string* OutDoorwayId) noexcept
    {
        for (const DoorwayPortal& Door : World.Doorways)
        {
            if (std::fabs(Point.Z - Door.Center.Z) > 180.0f)
            {
                continue;
            }
            const Vec3 Rel = Point - Door.Center;
            const Vec3 Normal = Door.Normal2D.Normalized2D();
            const Vec3 Tangent = {-Normal.Y, Normal.X, 0.0f};

            const float DepthAlongNormal = std::fabs(Vec3::Dot2D(Rel, Normal));
            const float LateralOffset = std::fabs(Vec3::Dot2D(Rel, Tangent));

            if (DepthAlongNormal <= TacticalAIConstants::DoorwayJamHalfDepthCm &&
                LateralOffset <= (0.5f * Door.WidthCm + 15.0f))
            {
                if (OutDoorwayId != nullptr)
                {
                    *OutDoorwayId = Door.Id;
                }
                return true;
            }
        }
        return false;
    }

    Vec3 FriendlySafetyAvoidance::ComputeDoorwayYieldPosition(
        const Vec3& AgentPos,
        const DoorwayPortal& Doorway,
        const PlayerMuzzleState& PlayerMuzzle,
        float SideSign) noexcept
    {
        const Vec3 Normal = Doorway.Normal2D.Normalized2D();
        const Vec3 Tangent = {-Normal.Y, Normal.X, 0.0f};

        // Determine which side of the doorway the agent is currently on
        const float SideAlongNormal = (Vec3::Dot2D(AgentPos - Doorway.Center, Normal) >= 0.0f) ? 1.0f : -1.0f;

        // Place yield point >= 180 cm clear along normal + lateral offset off doorway centerline
        Vec3 CandidateA = Doorway.Center + Normal * (SideAlongNormal * 165.0f) + Tangent * (SideSign * 135.0f);
        CandidateA.Z = AgentPos.Z;

        if (!IsPointInPlayerMuzzleCone(CandidateA, PlayerMuzzle))
        {
            return CandidateA;
        }

        // Flip lateral side if CandidateA sits inside the player's muzzle cone
        Vec3 CandidateB = Doorway.Center + Normal * (SideAlongNormal * 165.0f) - Tangent * (SideSign * 135.0f);
        CandidateB.Z = AgentPos.Z;
        return CandidateB;
    }

    // =========================================================================
    // Subsystem 4: EQS Cover Scorer (Exact Formula)
    // =========================================================================
    CoverScoreBreakdown EQSCoverScorer::ScoreCoverNode(
        const TacticalAgent& Agent,
        const CoverNode& Node,
        const Vec3& ThreatPos,
        const Vec3& SquadAnchorPos,
        const TacticalWorld& World,
        const SquadBlackboard& Blackboard,
        const PlayerMuzzleState* OptionalPlayerMuzzle) noexcept
    {
        CoverScoreBreakdown Out;
        Out.CoverId = Node.Id;

        // 1. Exclusive Blackboard Reservation Check & Dynamic Wall-Breach Unlock Gate
        if (Blackboard.IsCoverReservedByOther(Node.Id, Agent.AgentId) ||
            !World.IsCoverUnlockedByBreach(Node))
        {
            Out.HardPenalties = TacticalAIConstants::PenaltyReservedBySquadmate;
            Out.TotalScore = Out.HardPenalties;
            Out.Valid = false;
            return Out;
        }

        // 2. Active Grenade Blast Radius Avoidance
        for (const ActiveGrenadeThreat& G : Blackboard.GetActiveGrenades())
        {
            if (!G.Detonated && Vec3::Dist(Node.Pos, G.Origin) <= G.ScatterRadiusCm)
            {
                Out.HardPenalties += TacticalAIConstants::PenaltyAvoidGrenadeBlast;
            }
        }

        // 3. Friendly Etiquette: Avoid Player Barrel Cone (-1000) & Narrow Doorway Holds (-1000)
        if (Agent.Faction == EFaction::VietMinh_PAVN && OptionalPlayerMuzzle != nullptr)
        {
            if (FriendlySafetyAvoidance::IsPointInPlayerMuzzleCone(Node.Pos, *OptionalPlayerMuzzle))
            {
                Out.HardPenalties += TacticalAIConstants::PenaltyAvoidPlayerBarrel;
            }
            if (FriendlySafetyAvoidance::IsPointNearDoorwayHoldZone(Node.Pos, World))
            {
                Out.HardPenalties += TacticalAIConstants::PenaltyAvoidDoorwayJam;
            }
        }

        // 4. BlocksThreatLOS [0.0 .. 1.0]
        const Vec3 CoverFacingDir = Vec3::FromYawDeg(Node.FacingDeg);
        const Vec3 ToThreat = (ThreatPos - Node.Pos).Normalized2D();
        const float FacingAlignment = Vec3::Dot2D(CoverFacingDir, ToThreat);

        // Check raycast at crouch eye height (105 cm) from threat to cover occupant
        const Vec3 ThreatEye = {ThreatPos.X, ThreatPos.Y, ThreatPos.Z + 160.0f};
        const Vec3 CrouchEye = {Node.Pos.X, Node.Pos.Y, Node.Pos.Z + 100.0f};
        const bool PhysicalOccluded = !World.HasVisualLOS(ThreatEye, CrouchEye);

        if (FacingAlignment >= 0.35f)
        {
            Out.BlocksThreatLOS = PhysicalOccluded ? 1.0f : 0.85f;
        }
        else if (PhysicalOccluded)
        {
            Out.BlocksThreatLOS = 0.65f;
        }
        else
        {
            Out.BlocksThreatLOS = 0.0f;
        }

        // 5. OptimalWeaponRange [0.0 .. 1.0]
        const float ThreatDistCm = Vec3::Dist2D(Node.Pos, ThreatPos);
        if (ThreatDistCm >= Agent.Weapon.OptimalRangeMinCm && ThreatDistCm <= Agent.Weapon.OptimalRangeMaxCm)
        {
            Out.OptimalWeaponRange = 1.0f;
        }
        else if (ThreatDistCm < Agent.Weapon.OptimalRangeMinCm)
        {
            Out.OptimalWeaponRange = ClampFloat(ThreatDistCm / std::max(Agent.Weapon.OptimalRangeMinCm, 1.0f), 0.1f, 1.0f);
        }
        else
        {
            const float Excess = ThreatDistCm - Agent.Weapon.OptimalRangeMaxCm;
            const float Span = std::max(Agent.Weapon.MaxEffectiveRangeCm - Agent.Weapon.OptimalRangeMaxCm, 600.0f);
            Out.OptimalWeaponRange = ClampFloat(1.0f - (Excess / Span), 0.0f, 1.0f);
        }

        // 6. FlankAngleGain [0.0 .. 1.0]
        const Vec3 AnchorToThreat = ThreatPos - SquadAnchorPos;
        const Vec3 CoverToThreat = ThreatPos - Node.Pos;
        Out.FlankAngleDeg = AngleBetween2DDeg(AnchorToThreat, CoverToThreat);

        if (Agent.Role == ESquadRole::Flanker)
        {
            // Flankers strongly prefer lateral nodes with FlankAngle >= 45 deg (peaking around 75-105 deg)
            if (Out.FlankAngleDeg >= TacticalAIConstants::FlankerMinAngleDeg)
            {
                const float PeakDiff = std::fabs(Out.FlankAngleDeg - 85.0f);
                Out.FlankAngleGain = ClampFloat(1.0f - (PeakDiff / 95.0f), 0.45f, 1.0f);
            }
            else
            {
                Out.FlankAngleGain = 0.30f * (Out.FlankAngleDeg / TacticalAIConstants::FlankerMinAngleDeg);
            }
        }
        else
        {
            // Suppressors/Overwatch favor steady frontal-angled lanes (10-45 deg) with clear overwatch
            Out.FlankAngleGain = ClampFloat(1.0f - std::fabs(Out.FlankAngleDeg - 22.0f) / 90.0f, 0.15f, 0.85f);
        }

        // 7. DistancePenalty [0.0 .. 1.0]
        const float MoveDistCm = Vec3::Dist2D(Agent.Pos, Node.Pos);
        Out.DistancePenalty = ClampFloat(MoveDistCm / TacticalAIConstants::DistancePenaltyNormCm, 0.0f, 1.0f);

        // 8. ExposedToFlank [0.0 .. 1.0]
        if (FacingAlignment < 0.10f && !PhysicalOccluded)
        {
            Out.ExposedToFlank = 1.0f;
        }
        else if (FacingAlignment < 0.35f && !PhysicalOccluded)
        {
            Out.ExposedToFlank = 0.55f;
        }
        else
        {
            Out.ExposedToFlank = 0.0f;
        }

        // 9. Suppression Safety Bonus (prioritizes hard occluded cover when suppressed >= 40)
        if (Agent.Suppression >= TacticalAIConstants::SuppressionSafetyFloor)
        {
            const float SuppressionAlpha = ClampFloat(
                (Agent.Suppression - TacticalAIConstants::SuppressionSafetyFloor) /
                (100.0f - TacticalAIConstants::SuppressionSafetyFloor),
                0.0f,
                1.0f);
            const float HardCoverFactor =
                (Node.HeightType == ECoverHeightType::HighCorner ||
                 Node.HeightType == ECoverHeightType::HighLandmarkBanyan ||
                 Node.HeightType == ECoverHeightType::BreachCorner ||
                 PhysicalOccluded)
                    ? 1.0f
                    : 0.45f;
            Out.SuppressionSafetyBonus =
                TacticalAIConstants::WeightSuppressionSafetyBonus * SuppressionAlpha *
                (HardCoverFactor * Out.BlocksThreatLOS - Out.ExposedToFlank);
        }

        // 10. Dynamic Hanoi 1946 Wall-Breach Flank Bonus (exploits freshly opened 14cm partitions)
        if (!Node.RequiredBreachWallId.empty() && World.IsWallBreached(Node.RequiredBreachWallId))
        {
            const float RoleScale = (Agent.Role == ESquadRole::Flanker) ? 1.0f : 0.45f;
            Out.BreachFlankBonus = TacticalAIConstants::WeightBreachFlankBonus * RoleScale;
        }

        // Exact EQS Cover Scoring Formula + Suppression Safety & Dynamic Breach Flank Bonus:
        // Score = 0.40*LOSBlock + 0.25*OptRange + 0.20*FlankGain - 0.15*Dist - 0.50*Exposed + Safety + Breach + HardPenalties
        Out.TotalScore =
            TacticalAIConstants::WeightBlocksThreatLOS * Out.BlocksThreatLOS +
            TacticalAIConstants::WeightOptimalWeaponRange * Out.OptimalWeaponRange +
            TacticalAIConstants::WeightFlankAngleGain * Out.FlankAngleGain -
            TacticalAIConstants::WeightDistancePenalty * Out.DistancePenalty -
            TacticalAIConstants::WeightExposedToFlank * Out.ExposedToFlank +
            Out.SuppressionSafetyBonus +
            Out.BreachFlankBonus +
            Out.HardPenalties;

        Out.Valid = (Out.HardPenalties > -500.0f);
        return Out;
    }

    std::optional<CoverScoreBreakdown> EQSCoverScorer::SelectBestCover(
        const TacticalAgent& Agent,
        const Vec3& ThreatPos,
        const Vec3& SquadAnchorPos,
        int ActiveActFilter,
        const TacticalWorld& World,
        const SquadBlackboard& Blackboard,
        const PlayerMuzzleState* OptionalPlayerMuzzle,
        float NowSec,
        bool ForceReevaluate) noexcept
    {
        const CoverNode* CurrentNode = Agent.ReservedCoverId.empty() ? nullptr : World.FindCoverById(Agent.ReservedCoverId);
        std::optional<CoverScoreBreakdown> CurrentScore;

        if (CurrentNode != nullptr)
        {
            CurrentScore = ScoreCoverNode(Agent, *CurrentNode, ThreatPos, SquadAnchorPos, World, Blackboard, OptionalPlayerMuzzle);
        }

        const bool CurrentUnsafe = (!CurrentScore.has_value()) ||
                                   (!CurrentScore->Valid) ||
                                   (CurrentNode != nullptr && ActiveActFilter > 0 && CurrentNode->Act != ActiveActFilter);

        // Enforce strict CoverSwitchCooldown >= 2.5s unless emergency/invalid cover
        if (!CurrentUnsafe && !ForceReevaluate && !Blackboard.CanSwitchCover(Agent.AgentId, NowSec, false))
        {
            return CurrentScore;
        }

        std::optional<CoverScoreBreakdown> BestCandidate;
        for (const CoverNode& Node : World.CoverNodes)
        {
            if (ActiveActFilter > 0 && Node.Act != ActiveActFilter)
            {
                continue;
            }
            CoverScoreBreakdown Score = ScoreCoverNode(
                Agent, Node, ThreatPos, SquadAnchorPos, World, Blackboard, OptionalPlayerMuzzle);
            if (!Score.Valid)
            {
                continue;
            }
            // Anti-oscillation taboo: discourage bouncing straight back to just-vacated cover A -> B -> A
            if (Node.Id != Agent.ReservedCoverId &&
                Blackboard.IsCoverInRecentTaboo(Agent.AgentId, Node.Id, NowSec))
            {
                Score.TotalScore += TacticalAIConstants::PenaltyRecentCoverTaboo;
            }
            if (!BestCandidate.has_value() || Score.TotalScore > BestCandidate->TotalScore)
            {
                BestCandidate = Score;
            }
        }

        if (!BestCandidate.has_value())
        {
            return CurrentScore;
        }

        // Anti-oscillation hysteresis: require meaningful score gain to abandon valid cover
        if (!CurrentUnsafe && CurrentScore.has_value() &&
            BestCandidate->CoverId != CurrentScore->CoverId &&
            BestCandidate->TotalScore < (CurrentScore->TotalScore + TacticalAIConstants::MinCoverScoreGainToSwitch))
        {
            return CurrentScore;
        }

        return BestCandidate;
    }

    // =========================================================================
    // Subsystem 5: Fire-and-Maneuver Squad Coordinator
    // =========================================================================
    void SquadTacticsCoordinator::AssignFireAndManeuverRoles(
        std::vector<TacticalAgent>& SquadAgents,
        const Vec3& ThreatLKP) noexcept
    {
        std::vector<std::size_t> ActiveIndices;
        for (std::size_t I = 0; I < SquadAgents.size(); ++I)
        {
            if (SquadAgents[I].IsAlive && SquadAgents[I].State != EAgentState::EvadingGrenade)
            {
                ActiveIndices.push_back(I);
            }
        }

        if (ActiveIndices.empty())
        {
            return;
        }

        // Rank candidates for Suppressor vs Flanker based on archetype & distance to LKP
        auto SuppressorAffinity = [&](const TacticalAgent& A) -> float
        {
            float Score = 0.0f;
            if (A.Archetype == EArchetype::FR_03_BunkerSuppressor) Score += 3.0f;
            else if (A.Archetype == EArchetype::FR_01_TrenchRifleman) Score += 2.2f;
            else if (A.Archetype == EArchetype::FR_04_GarrisonNCO) Score += 1.0f;
            else if (A.Archetype == EArchetype::FR_02_TrenchSweeper) Score += 0.5f;

            if (A.IsPinned()) Score -= 2.0f;
            else if (A.Role == ESquadRole::Suppressor) Score += 0.45f; // Role stickiness hysteresis
            const float Dist = Vec3::Dist2D(A.Pos, ThreatLKP);
            Score -= ClampFloat(Dist / 6000.0f, 0.0f, 0.8f);
            return Score;
        };

        std::sort(ActiveIndices.begin(), ActiveIndices.end(), [&](std::size_t A, std::size_t B)
        {
            return SuppressorAffinity(SquadAgents[A]) > SuppressorAffinity(SquadAgents[B]);
        });

        // Dynamic split for 2..4 soldier squad: 1-2 Suppressors + 1-2 Flankers
        const std::size_t NumActive = ActiveIndices.size();
        const std::size_t TargetSuppressors = (NumActive <= 1) ? 1 : (NumActive / 2);

        for (std::size_t K = 0; K < NumActive; ++K)
        {
            TacticalAgent& Agent = SquadAgents[ActiveIndices[K]];
            Agent.Role = (K < TargetSuppressors) ? ESquadRole::Suppressor : ESquadRole::Flanker;
        }
    }

    void SquadTacticsCoordinator::ApplyBulletNearMissSuppression(
        TacticalAgent& Agent,
        const WeaponAIProfile& IncomingWeapon,
        float PassDistanceCm,
        float NowSec,
        SquadBlackboard& Blackboard,
        std::vector<CalloutEvent>& OutCallouts)
    {
        if (!Agent.IsAlive || PassDistanceCm > IncomingWeapon.WhizRadiusAICm)
        {
            return;
        }

        const bool WasPinned = Agent.IsPinned();
        Agent.Suppression = ClampFloat(Agent.Suppression + IncomingWeapon.NearMissSuppressionImpulse, 0.0f, 100.0f);

        if (Agent.IsPinned())
        {
            Agent.Stance = EStance::Crouching;
            if (Agent.State != EAgentState::EvadingGrenade)
            {
                Agent.State = EAgentState::PinnedDucking;
            }

            if (!WasPinned)
            {
                CalloutEvent Ev;
                Ev.SpeakerId = Agent.AgentId;
                Ev.Faction = Agent.Faction;
                Ev.WorldPos = Agent.Pos;
                Ev.TimestampSec = NowSec;
                Ev.IsCriticalTelegraph = false;

                if (Agent.Faction == EFaction::FrenchUnion_CEFEO)
                {
                    Ev.TelegraphId = CalloutIds::FR_Audio_Suppressed;
                    Ev.AudioLocId = CalloutIds::FR_Audio_Suppressed;
                    Ev.LineText = "Baissez la tete! Trop de feu!";
                }
                else
                {
                    Ev.TelegraphId = CalloutIds::VI_Audio_Suppressed;
                    Ev.AudioLocId = CalloutIds::VI_Audio_Suppressed;
                    Ev.LineText = "Ban rat qua - khong ngang duoc!";
                }
                Blackboard.TryEmitCallout(Ev, TacticalAIConstants::StandardCalloutCooldownSec, OutCallouts);
            }
        }
    }

    void SquadTacticsCoordinator::UpdateSuppressionDecay(TacticalAgent& Agent, float DtSec) noexcept
    {
        Agent.Suppression = std::max(0.0f, Agent.Suppression - TacticalAIConstants::SuppressionDecayPerSec * DtSec);
        if (Agent.State == EAgentState::PinnedDucking &&
            Agent.Suppression <= TacticalAIConstants::SuppressionRecoverThreshold)
        {
            Agent.State = EAgentState::InCoverPeeking;
        }
    }

    bool SquadTacticsCoordinator::UpdateGrenadeEvasion(
        TacticalAgent& Agent,
        const TacticalWorld& World,
        SquadBlackboard& Blackboard,
        float NowSec,
        std::vector<CalloutEvent>& OutCallouts)
    {
        const ActiveGrenadeThreat* NearestThreat = nullptr;
        float NearestDist = std::numeric_limits<float>::infinity();

        for (const ActiveGrenadeThreat& G : Blackboard.GetActiveGrenades())
        {
            if (G.Detonated) continue;
            const float Dist = Vec3::Dist(Agent.Pos, G.Origin);
            if (Dist <= G.ScatterRadiusCm && Dist < NearestDist)
            {
                NearestDist = Dist;
                NearestThreat = &G;
            }
        }

        if (NearestThreat == nullptr)
        {
            if (Agent.GrenadeReaction.EvasionActive)
            {
                Agent.GrenadeReaction = {};
                if (Agent.State == EAgentState::EvadingGrenade)
                {
                    Agent.State = EAgentState::IdleHold;
                }
            }
            return false;
        }

        // Start human 0.35s reaction timer upon first perceiving grenade
        if (Agent.GrenadeReaction.ActiveGrenadeId != NearestThreat->GrenadeId)
        {
            Agent.GrenadeReaction.ActiveGrenadeId = NearestThreat->GrenadeId;
            Agent.GrenadeReaction.FirstPerceivedTimeSec = NowSec;
            Agent.GrenadeReaction.TelegraphEmitted = false;
            Agent.GrenadeReaction.EvasionActive = false;
        }

        const float ReactionElapsed = NowSec - Agent.GrenadeReaction.FirstPerceivedTimeSec;
        if (ReactionElapsed + 1e-4f < TacticalAIConstants::GrenadeReactionDelaySec)
        {
            // Human perception lag before shout + sprint!
            return false;
        }

        // Trigger CRITICAL grenade telegraph ("LOC_FR_TAC_GRENADE" -> "Grenade!") & sprint/dive escape
        if (!Agent.GrenadeReaction.TelegraphEmitted)
        {
            CalloutEvent Ev;
            Ev.SpeakerId = Agent.AgentId;
            Ev.Faction = Agent.Faction;
            Ev.WorldPos = Agent.Pos;
            Ev.TimestampSec = NowSec;
            Ev.IsCriticalTelegraph = true;

            if (Agent.Faction == EFaction::FrenchUnion_CEFEO)
            {
                if (NearestThreat->IsBomBaCang)
                {
                    Ev.TelegraphId = CalloutIds::FR_HN46_AntiTank;
                    Ev.AudioLocId = CalloutIds::FR_HN46_AntiTank;
                    Ev.LineText = "Mine antichar! Feu sur le coureur!";
                }
                else
                {
                    Ev.TelegraphId = CalloutIds::FR_Telegraph_Grenade;
                    Ev.AudioLocId = CalloutIds::FR_Audio_Grenade;
                    Ev.LineText = "Grenade!";
                }
            }
            else
            {
                Ev.TelegraphId = CalloutIds::VI_Telegraph_Grenade;
                Ev.AudioLocId = CalloutIds::VI_Audio_Grenade;
                Ev.LineText = "Luu dan! Nam xuong!";
            }

            Blackboard.TryEmitCallout(Ev, 0.0f, OutCallouts);
            Agent.GrenadeReaction.TelegraphEmitted = true;

            // Pick safe unreserved cover outside escape radius (680 cm OF-37 / 780 cm Bom ba cang),
            // preferring cover oriented toward the threat/facing direction, or sprint radially away.
            const float RequiredSafeRadius = NearestThreat->IsBomBaCang
                ? TacticalAIConstants::BomBaCangSafeEscapeRadiusCm
                : TacticalAIConstants::GrenadeSafeEscapeRadiusCm;

            const Vec3 ThreatDirHint = Agent.Memory.HasValidLKP
                ? (Agent.Memory.LastKnownPos - Agent.Pos).Normalized2D()
                : Vec3::FromYawDeg(Agent.FacingDeg);

            const CoverNode* SafeCover = nullptr;
            float BestEscapeCost = std::numeric_limits<float>::infinity();
            for (const CoverNode& Node : World.CoverNodes)
            {
                if (!World.IsCoverUnlockedByBreach(Node)) continue;
                if (Blackboard.IsCoverReservedByOther(Node.Id, Agent.AgentId)) continue;
                const float DistFromBlast = Vec3::Dist(Node.Pos, NearestThreat->Origin);
                const float DistFromAgent = Vec3::Dist(Node.Pos, Agent.Pos);
                if (DistFromBlast >= RequiredSafeRadius && DistFromAgent <= 1600.0f)
                {
                    // Prefer cover facing toward the threat rather than an exposed backwards-facing berm
                    const Vec3 CoverFwd = Vec3::FromYawDeg(Node.FacingDeg);
                    const float FacingDot = Vec3::Dot2D(CoverFwd, ThreatDirHint);
                    const float FacingPenaltyCm = (FacingDot >= 0.25f) ? 0.0f : 900.0f;
                    const float EscapeCost = DistFromAgent + FacingPenaltyCm;
                    if (EscapeCost < BestEscapeCost)
                    {
                        BestEscapeCost = EscapeCost;
                        SafeCover = &Node;
                    }
                }
            }

            if (SafeCover != nullptr && Blackboard.TryReserveCover(Agent.AgentId, SafeCover->Id, NowSec, true))
            {
                Agent.ReservedCoverId = SafeCover->Id;
                Agent.GrenadeReaction.EscapeTargetPos = SafeCover->Pos;
            }
            else
            {
                Blackboard.ReleaseCoverForAgent(Agent.AgentId);
                Agent.ReservedCoverId.clear();
                Vec3 Away = (Agent.Pos - NearestThreat->Origin).Normalized2D();
                Agent.GrenadeReaction.EscapeTargetPos = NearestThreat->Origin + Away * RequiredSafeRadius;
                Agent.GrenadeReaction.EscapeTargetPos.Z = Agent.Pos.Z;
            }
        }

        Agent.GrenadeReaction.EvasionActive = true;
        Agent.Role = ESquadRole::EvadingGrenade;
        Agent.State = EAgentState::EvadingGrenade;
        Agent.MoveGoalPos = Agent.GrenadeReaction.EscapeTargetPos;
        Agent.HasMoveGoal = true;

        // Dive prone if fuse is almost spent and still within blast injury radius
        if (NearestThreat->FuseRemainingSec <= 0.45f && NearestDist <= NearestThreat->LethalRadiusCm)
        {
            Agent.Stance = EStance::Prone;
        }
        else
        {
            Agent.Stance = EStance::Standing;
        }
        return true;
    }

    void SquadTacticsCoordinator::TickEnemySquad(
        std::vector<TacticalAgent>& EnemySquad,
        const PlayerMuzzleState& PlayerState,
        int ActiveAct,
        const TacticalWorld& World,
        SquadBlackboard& EnemyBlackboard,
        float DtSec,
        float NowSec,
        std::vector<CalloutEvent>& OutCallouts)
    {
        EnemyBlackboard.TickGrenadesAtTime(DtSec, NowSec);

        // Compute squad centroid anchor & shared LKP
        Vec3 SquadAnchor{0.0f, 0.0f, 0.0f};
        Vec3 SharedThreatLKP = PlayerState.Position;
        float BestLKPTime = -1000.0f;
        int AliveCount = 0;

        for (const TacticalAgent& Agent : EnemySquad)
        {
            if (!Agent.IsAlive) continue;
            SquadAnchor += Agent.Pos;
            ++AliveCount;
            if (Agent.Memory.HasValidLKP && Agent.Memory.LastSeenTimeSec > BestLKPTime)
            {
                BestLKPTime = Agent.Memory.LastSeenTimeSec;
                SharedThreatLKP = Agent.Memory.GetBoundedSuppressTarget(NowSec);
            }
        }

        if (AliveCount > 0)
        {
            SquadAnchor = SquadAnchor / static_cast<float>(AliveCount);
        }

        // 1. Dynamic Fire-and-Maneuver Role Assignment (Suppressor + Flanker split)
        AssignFireAndManeuverRoles(EnemySquad, SharedThreatLKP);

        // Check whether at least one Suppressor is actively holding/firing
        bool SquadHasActiveSuppression = false;
        for (const TacticalAgent& Agent : EnemySquad)
        {
            if (Agent.IsAlive && Agent.Role == ESquadRole::Suppressor &&
                !Agent.IsPinned() && Agent.State != EAgentState::EvadingGrenade)
            {
                SquadHasActiveSuppression = true;
                break;
            }
        }

        // 2. Per-Agent Tactical Update
        for (TacticalAgent& Agent : EnemySquad)
        {
            Agent.FiredShotThisTick = false;
            if (!Agent.IsAlive) continue;

            UpdateSuppressionDecay(Agent, DtSec);

            // Visual & Acoustic Perception (zero wallhack)
            HumanizedPerception::UpdateVisualPerception(
                Agent,
                PlayerState.Position,
                PlayerState.Velocity,
                PlayerState.Stance,
                PlayerState.IsFiringThisTick,
                PlayerState.ActiveWeapon,
                World,
                DtSec,
                NowSec);

            if (PlayerState.IsFiringThisTick)
            {
                HumanizedPerception::ProcessWeaponFiredStimulus(
                    Agent, PlayerState.ActiveWeapon, PlayerState.Position, World, NowSec);
            }

            // Highest Priority: Grenade Evasion (0.35s reaction delay + "LOC_FR_TAC_GRENADE")
            if (UpdateGrenadeEvasion(Agent, World, EnemyBlackboard, NowSec, OutCallouts))
            {
                MoveAgentToward(Agent, Agent.MoveGoalPos, Agent.SprintSpeedCmPerSec, DtSec);
                continue;
            }

            // Reload Timer Handling
            if (Agent.ReloadRemainingSec > 0.0f)
            {
                Agent.ReloadRemainingSec = std::max(0.0f, Agent.ReloadRemainingSec - DtSec);
                Agent.State = EAgentState::Reloading;
                Agent.Stance = EStance::Crouching;
                if (Agent.ReloadRemainingSec <= 0.0f)
                {
                    Agent.AmmoInMag = Agent.Weapon.MagCapacity;
                    Agent.State = EAgentState::InCoverPeeking;
                }
                continue;
            }

            const Vec3 ThreatTarget = Agent.Memory.HasValidLKP
                ? Agent.Memory.GetBoundedSuppressTarget(NowSec)
                : SharedThreatLKP;

            // EQS Cover Selection (honors CoverSwitchCooldown >= 2.5s & exclusive Blackboard reservation)
            const auto BestCover = EQSCoverScorer::SelectBestCover(
                Agent, ThreatTarget, SquadAnchor, ActiveAct, World, EnemyBlackboard, nullptr, NowSec, false);

            if (BestCover.has_value() && BestCover->CoverId != Agent.ReservedCoverId)
            {
                const bool Emergency = Agent.ReservedCoverId.empty();
                if (EnemyBlackboard.TryReserveCover(Agent.AgentId, BestCover->CoverId, NowSec, Emergency))
                {
                    Agent.ReservedCoverId = BestCover->CoverId;
                    if (const CoverNode* Node = World.FindCoverById(BestCover->CoverId))
                    {
                        Agent.MoveGoalPos = Node->Pos;
                        Agent.HasMoveGoal = true;
                        Agent.State = (Agent.Role == ESquadRole::Flanker)
                            ? EAgentState::FlankingBound
                            : EAgentState::MovingToCover;

                        if (Agent.Role == ESquadRole::Flanker && BestCover->FlankAngleDeg >= TacticalAIConstants::FlankerMinAngleDeg)
                        {
                            CalloutEvent Ev;
                            Ev.SpeakerId = Agent.AgentId;
                            Ev.Faction = EFaction::FrenchUnion_CEFEO;
                            Ev.TelegraphId = (Node->Pos.Y >= SquadAnchor.Y) ? CalloutIds::FR_Audio_FlankLeft : CalloutIds::FR_Audio_FlankRight;
                            Ev.AudioLocId = Ev.TelegraphId;
                            Ev.LineText = (Node->Pos.Y >= SquadAnchor.Y) ? "Par la gauche! Contournez!" : "A droite, dans le boyau!";
                            Ev.WorldPos = Agent.Pos;
                            Ev.TimestampSec = NowSec;
                            EnemyBlackboard.TryEmitCallout(Ev, TacticalAIConstants::StandardCalloutCooldownSec, OutCallouts);
                        }
                    }
                }
            }

            // Movement Execution (Flankers bound faster while Suppressors pin)
            if (Agent.HasMoveGoal)
            {
                const float DistToGoal = Vec3::Dist2D(Agent.Pos, Agent.MoveGoalPos);
                if (DistToGoal > 18.0f)
                {
                    const float MoveSpeed = (Agent.Role == ESquadRole::Flanker && SquadHasActiveSuppression)
                        ? Agent.SprintSpeedCmPerSec
                        : Agent.MoveSpeedCmPerSec;
                    MoveAgentToward(Agent, Agent.MoveGoalPos, MoveSpeed, DtSec);
                    Agent.FacingDeg = YawDegFromDir2D(ThreatTarget - Agent.Pos);
                    continue;
                }
                Agent.HasMoveGoal = false;
                Agent.Velocity = {0.0f, 0.0f, 0.0f};
            }

            // In-Cover Combat Behavior (Pinned Ducking vs Suppressing LKP vs Peeking Fire)
            Agent.FacingDeg = YawDegFromDir2D(ThreatTarget - Agent.Pos);
            Agent.FireCooldownSec = std::max(0.0f, Agent.FireCooldownSec - DtSec);

            if (Agent.IsPinned())
            {
                Agent.State = EAgentState::PinnedDucking;
                Agent.Stance = EStance::Crouching;
                continue;
            }

            Agent.State = (Agent.Role == ESquadRole::Suppressor)
                ? EAgentState::SuppressingLKP
                : EAgentState::InCoverPeeking;
            Agent.Stance = EStance::Standing;

            if (Agent.FireCooldownSec <= 0.0f && (Agent.Memory.TargetLocked || Agent.Memory.HasValidLKP))
            {
                // Shoot only if direct LOS OR suppressive LKP burst (never wallhack precision!)
                Agent.LastShotSpreadDeg = HumanizedPerception::ComputeAimSpreadDeg(Agent, NowSec);
                Agent.FiredShotThisTick = true;
                Agent.FireCooldownSec = Agent.Weapon.MinTimeBetweenShotsSec;
                if (Agent.Memory.HasDirectLOS)
                {
                    ++Agent.Memory.AcquisitionShotsFired;
                }
                else
                {
                    CalloutEvent Ev;
                    Ev.SpeakerId = Agent.AgentId;
                    Ev.Faction = EFaction::FrenchUnion_CEFEO;
                    Ev.TelegraphId = CalloutIds::FR_Audio_BlindFire;
                    Ev.AudioLocId = CalloutIds::FR_Audio_BlindFire;
                    Ev.LineText = "Je vois rien! Tirez dans la fumee!";
                    Ev.WorldPos = Agent.Pos;
                    Ev.TimestampSec = NowSec;
                    EnemyBlackboard.TryEmitCallout(Ev, TacticalAIConstants::StandardCalloutCooldownSec, OutCallouts);
                }

                if (Agent.Role == ESquadRole::Suppressor)
                {
                    CalloutEvent Ev;
                    Ev.SpeakerId = Agent.AgentId;
                    Ev.Faction = EFaction::FrenchUnion_CEFEO;
                    Ev.TelegraphId = CalloutIds::FR_Audio_Suppressing;
                    Ev.AudioLocId = CalloutIds::FR_Audio_Suppressing;
                    Ev.LineText = "Clouez-les! Feu soutenu!";
                    Ev.WorldPos = Agent.Pos;
                    Ev.TimestampSec = NowSec;
                    EnemyBlackboard.TryEmitCallout(Ev, TacticalAIConstants::StandardCalloutCooldownSec, OutCallouts);
                }

                --Agent.AmmoInMag;
                if (Agent.AmmoInMag <= 0)
                {
                    Agent.ReloadRemainingSec = Agent.Weapon.ReloadEmptySec;
                    Agent.State = EAgentState::Reloading;
                    Agent.Stance = EStance::Crouching;

                    CalloutEvent ReloadEv;
                    ReloadEv.SpeakerId = Agent.AgentId;
                    ReloadEv.Faction = EFaction::FrenchUnion_CEFEO;
                    ReloadEv.TelegraphId = CalloutIds::FR_Audio_Reload;
                    ReloadEv.AudioLocId = CalloutIds::FR_Audio_Reload;
                    ReloadEv.LineText = "Je recharge! Couvrez!";
                    ReloadEv.WorldPos = Agent.Pos;
                    ReloadEv.TimestampSec = NowSec;
                    EnemyBlackboard.TryEmitCallout(ReloadEv, TacticalAIConstants::StandardCalloutCooldownSec, OutCallouts);
                }
            }
        }
    }

    void SquadTacticsCoordinator::TickAlliedSquad(
        std::vector<TacticalAgent>& AlliedSquad,
        const PlayerMuzzleState& PlayerState,
        const Vec3& PrimaryEnemyThreatPos,
        int ActiveAct,
        const TacticalWorld& World,
        SquadBlackboard& AlliedBlackboard,
        float DtSec,
        float NowSec,
        std::vector<CalloutEvent>& OutCallouts)
    {
        AlliedBlackboard.TickGrenadesAtTime(DtSec, NowSec);

        for (std::size_t Idx = 0; Idx < AlliedSquad.size(); ++Idx)
        {
            TacticalAgent& Ally = AlliedSquad[Idx];
            Ally.FiredShotThisTick = false;
            if (!Ally.IsAlive) continue;

            UpdateSuppressionDecay(Ally, DtSec);

            // 1. Highest Priority: Grenade Evasion
            if (UpdateGrenadeEvasion(Ally, World, AlliedBlackboard, NowSec, OutCallouts))
            {
                MoveAgentToward(Ally, Ally.MoveGoalPos, Ally.SprintSpeedCmPerSec, DtSec);
                continue;
            }

            // 2. Friendly Etiquette Priority A: Immediate Escape from Player +/-18 deg / 400 cm Muzzle Cone
            const bool InPlayerCone = FriendlySafetyAvoidance::IsPointInPlayerMuzzleCone(Ally.Pos, PlayerState);
            if (InPlayerCone)
            {
                Ally.ContinuousTimeInPlayerConeSec += DtSec;
                Ally.State = EAgentState::YieldingPlayerBarrel;
                Ally.Stance = EStance::Crouching;

                const Vec3 EscapeDir = FriendlySafetyAvoidance::ComputeBarrelAvoidanceSteering(Ally.Pos, PlayerState);
                const Vec3 SidestepTarget = Ally.Pos + EscapeDir * 160.0f;
                MoveAgentToward(Ally, SidestepTarget, Ally.SprintSpeedCmPerSec, DtSec);

                // Release cover if the reserved cover itself is swept by player's barrel
                if (const CoverNode* Node = World.FindCoverById(Ally.ReservedCoverId))
                {
                    if (FriendlySafetyAvoidance::IsPointInPlayerMuzzleCone(Node->Pos, PlayerState))
                    {
                        AlliedBlackboard.ReleaseCoverForAgent(Ally.AgentId);
                        Ally.ReservedCoverId.clear();
                    }
                }

                // Bark friendly fire warning if player barrel points directly at ally (<= 8 deg)
                const float AimAngle = AngleBetween2DDeg(PlayerState.AimForward2D, Ally.Pos - PlayerState.Position);
                if (AimAngle <= 8.0f)
                {
                    CalloutEvent FFEv;
                    FFEv.SpeakerId = Ally.AgentId;
                    FFEv.Faction = EFaction::VietMinh_PAVN;
                    FFEv.TelegraphId = CalloutIds::VI_Audio_FriendlyFire;
                    FFEv.AudioLocId = CalloutIds::VI_Audio_FriendlyFire;
                    FFEv.LineText = "Can than! Quan ta!";
                    FFEv.WorldPos = Ally.Pos;
                    FFEv.TimestampSec = NowSec;
                    AlliedBlackboard.TryEmitCallout(FFEv, TacticalAIConstants::FriendlyFireCalloutCooldownSec, OutCallouts);
                }
                continue;
            }
            Ally.ContinuousTimeInPlayerConeSec = 0.0f;

            // 3. Friendly Etiquette Priority B: Never Stall or Park Inside 110-140 cm Doorways
            std::string BlockingDoorId;
            if (FriendlySafetyAvoidance::IsPointInsideDoorwayCorridor(Ally.Pos, World, &BlockingDoorId))
            {
                Ally.ContinuousTimeInDoorwaySec += DtSec;
                for (const DoorwayPortal& Door : World.Doorways)
                {
                    if (Door.Id == BlockingDoorId)
                    {
                        const float SideSign = (Idx % 2 == 0) ? 1.0f : -1.0f;
                        const Vec3 YieldPos = FriendlySafetyAvoidance::ComputeDoorwayYieldPosition(
                            Ally.Pos, Door, PlayerState, SideSign);
                        Ally.State = EAgentState::YieldingDoorway;
                        MoveAgentToward(Ally, YieldPos, Ally.SprintSpeedCmPerSec, DtSec);
                        break;
                    }
                }
                continue;
            }
            Ally.ContinuousTimeInDoorwaySec = 0.0f;

            // 4. Tactical Allied Cover Selection (Strictly penalized -1000 for player barrel & doorway holds)
            const auto BestCover = EQSCoverScorer::SelectBestCover(
                Ally,
                PrimaryEnemyThreatPos,
                PlayerState.Position,
                ActiveAct,
                World,
                AlliedBlackboard,
                &PlayerState,
                NowSec,
                false);

            if (BestCover.has_value() && BestCover->CoverId != Ally.ReservedCoverId)
            {
                const bool Emergency = Ally.ReservedCoverId.empty();
                if (AlliedBlackboard.TryReserveCover(Ally.AgentId, BestCover->CoverId, NowSec, Emergency))
                {
                    Ally.ReservedCoverId = BestCover->CoverId;
                    if (const CoverNode* Node = World.FindCoverById(BestCover->CoverId))
                    {
                        Ally.MoveGoalPos = Node->Pos;
                        Ally.HasMoveGoal = true;
                        Ally.State = EAgentState::MovingToCover;
                    }
                }
            }

            if (Ally.HasMoveGoal)
            {
                const float Dist = Vec3::Dist2D(Ally.Pos, Ally.MoveGoalPos);
                if (Dist > 18.0f)
                {
                    // Check if next step would walk into player's barrel cone; steer laterally around it!
                    const Vec3 StepDir = (Ally.MoveGoalPos - Ally.Pos).Normalized2D();
                    const Vec3 LookAhead = Ally.Pos + StepDir * 95.0f;
                    if (FriendlySafetyAvoidance::IsPointInPlayerMuzzleCone(LookAhead, PlayerState))
                    {
                        const Vec3 AvoidDir = FriendlySafetyAvoidance::ComputeBarrelAvoidanceSteering(LookAhead, PlayerState);
                        MoveAgentToward(Ally, Ally.Pos + AvoidDir * 140.0f, Ally.MoveSpeedCmPerSec, DtSec);
                    }
                    else
                    {
                        MoveAgentToward(Ally, Ally.MoveGoalPos, Ally.MoveSpeedCmPerSec, DtSec);
                    }
                    continue;
                }
                Ally.HasMoveGoal = false;
                Ally.Velocity = {0.0f, 0.0f, 0.0f};
            }

            Ally.FacingDeg = YawDegFromDir2D(PrimaryEnemyThreatPos - Ally.Pos);
            Ally.State = Ally.IsPinned() ? EAgentState::PinnedDucking : EAgentState::SuppressingLKP;
            Ally.Stance = Ally.IsPinned() ? EStance::Crouching : EStance::Standing;
        }
    }

} // namespace Project54::AI
