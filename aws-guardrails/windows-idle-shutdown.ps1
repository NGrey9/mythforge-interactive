<#
.SYNOPSIS
    Layer 3 Guardrail - Tu dong tat may ao Windows EC2 khi ranh (Idle Auto-Shutdown).
.DESCRIPTION
    Cai dat script nay BEN TRONG may ao Windows AWS (g5.2xlarge) qua Windows Task Scheduler
    chay moi 10 phut. Neu nguoi dung khong con thao tac (Idle >= 25 phut) va CPU < 15%,
    Windows se tu dong tat (shutdown /s) -> EC2 chuyen sang trang thai Stopped -> dung tinh tien GPU ngay lap tuc!
#>

param(
    [int]$IdleThresholdMinutes = 25,
    [int]$CpuThresholdPercent = 15
)

Add-Type @"
using System;
using System.Runtime.InteropServices;

public struct LASTINPUTINFO {
    public uint cbSize;
    public uint dwTime;
}

public class IdleTimeHelper {
    [DllImport("user32.dll")]
    static extern bool GetLastInputInfo(ref LASTINPUTINFO plii);

    public static TimeSpan GetIdleTime() {
        LASTINPUTINFO info = new LASTINPUTINFO();
        info.cbSize = (uint)Marshal.SizeOf(info);
        if (!GetLastInputInfo(ref info)) {
            return TimeSpan.Zero;
        }
        uint idleTicks = unchecked((uint)Environment.TickCount - info.dwTime);
        return TimeSpan.FromMilliseconds(idleTicks);
    }
}
"@

$logPath = "C:\ProgramData\ue5-idle-watchdog.log"
$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

# 1. Kiem tra thoi gian khong co thao tac chuot/ban phim
$idleMinutes = [math]::Round(([IdleTimeHelper]::GetIdleTime()).TotalMinutes, 2)

# 2. Kiem tra muc tai CPU trung binh (tranh tat khi dang compile shader / package build)
$cpuSamples = (Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 2 -MaxSamples 3).CounterSamples
$avgCpu = [math]::Round(($cpuSamples | Measure-Object -Property CookedValue -Average).Average, 2)

# 3. Kiem tra uptime he thong (khong tat neu may vua moi khoi dong < 15 phut)
$os = Get-CimInstance Win32_OperatingSystem
$uptimeMinutes = [math]::Round(((Get-Date) - $os.LastBootUpTime).TotalMinutes, 2)

"$timestamp | Uptime: ${uptimeMinutes}m | Idle: ${idleMinutes}m | CPU: ${avgCpu}%" | Out-File -FilePath $logPath -Append -Encoding utf8

if ($uptimeMinutes -ge 15 -and $idleMinutes -ge $IdleThresholdMinutes -and $avgCpu -lt $CpuThresholdPercent) {
    "$timestamp | TRIGGERED AUTO-SHUTDOWN (Idle >= ${IdleThresholdMinutes}m & CPU < ${CpuThresholdPercent}%)" | Out-File -FilePath $logPath -Append -Encoding utf8
    Stop-Computer -Force
}
