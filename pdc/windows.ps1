$ErrorActionPreference = 'Stop'
$WarningPreference = 'SilentlyContinue'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
function Read-Section($name, [scriptblock]$query) {
    try {
        $items = @(& $query)
        $data = @{name=$name; rows=$items}
    } catch {
        $data = @{name=$name; rows=$null}
    }
    ConvertTo-Json -InputObject $data -Compress -Depth 4
}

Read-Section cpu { Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors }
Read-Section gpu { Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion }
Read-Section board { Get-CimInstance Win32_BaseBoard | Select-Object Manufacturer,Product }
Read-Section memory { Get-CimInstance Win32_PhysicalMemory | Select-Object Manufacturer,Capacity,ConfiguredClockSpeed }
Read-Section drives { Get-CimInstance Win32_DiskDrive | Select-Object Model,InterfaceType,Size }
Read-Section devices {
    Get-CimInstance Win32_PnPEntity -Filter 'Present=True' |
        Select-Object -First 1500 Name,Status,ConfigManagerErrorCode,DeviceID
}
Read-Section drivers {
    Get-CimInstance Win32_PnPSignedDriver |
        Select-Object -First 1500 DeviceName,DriverProviderName,DriverVersion,DeviceID
}
Read-Section startup {
    Get-CimInstance Win32_StartupCommand | Select-Object -First 200 | ForEach-Object {
        $exe = $null
        $company = $null
        if ($_.Command -match '^\s*"?([^"]+?\.exe)(?:"|\s|$)') {
            $exe = $Matches[1]
            if ($exe -match '^[A-Za-z]:\\(Program Files( \(x86\))?|Windows)\\' -and $exe -notmatch '\.\.|[/:].*:') {
                try {
                    if ([IO.DriveInfo]::new($exe.Substring(0,3)).DriveType -eq 'Fixed') {
                        $company = [Diagnostics.FileVersionInfo]::GetVersionInfo($exe).CompanyName
                    }
                } catch {}
            }
        }
        [pscustomobject]@{Name=$_.Name; Executable=$exe; Publisher=$company}
    }
}
Read-Section events {
    try {
        Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=(Get-Date).AddDays(-30);
            Id=41,6008,1001,219,4101,10110,10111,7,51,153} -MaxEvents 300 |
        ForEach-Object {
            $code = $null
            if ($_.Id -eq 41 -and $_.ProviderName -eq 'Microsoft-Windows-Kernel-Power') {
                $code = $_.Properties[0].Value
            }
            [pscustomobject]@{Id=$_.Id; Provider=$_.ProviderName; Time=$_.TimeCreated.ToString('yyyy-MM-dd HH:mm:ss'); Code=$code}
        }
    } catch {
        if ($_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*') { throw }
    }
}
Read-Section disks {
    Get-CimInstance -Namespace root/Microsoft/Windows/Storage -ClassName MSFT_PhysicalDisk |
        Select-Object FriendlyName,HealthStatus,Size,MediaType
}
Read-Section smart {
    Get-CimInstance -Namespace root/wmi -ClassName MSStorageDriver_FailurePredictStatus |
        Where-Object Active | Select-Object PredictFailure
}
