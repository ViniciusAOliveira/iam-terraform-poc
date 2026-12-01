$ErrorActionPreference = "Stop"
$simulator = (Resolve-Path (Join-Path $PSScriptRoot "../../simulator/mock_az.py")).Path
if ($env:OS -eq "Windows_NT") {
    $script:mockPath = (& wsl.exe --exec wslpath -a $simulator).Trim()
    if ($LASTEXITCODE -ne 0) { throw "Cannot resolve simulator path in WSL." }
} else {
    $script:mockPath = $simulator
}

function az {
    if ($env:OS -eq "Windows_NT") {
        & wsl.exe --exec python3 $script:mockPath @args
    } else {
        & python3 $script:mockPath @args
    }
    if ($LASTEXITCODE -ne 0) { throw "Offline simulator command failed." }
}

$environments = @("dev", "prod")
$owners = @("alex@example.invalid", "blair@example.invalid")

foreach ($environment in $environments) {
    foreach ($suffix in @("", "_pim")) {
        $groupName = "lab_${environment}_developers${suffix}"
        $group = az ad group list --display-name $groupName --query '[0].id' --output tsv
        if (-not $group) {
            $group = az ad group create --display-name $groupName --mail-nickname $groupName --query id --output tsv
        }
        foreach ($owner in $owners) {
            $ownerId = az ad user show --id $owner --query id --output tsv
            $exists = az ad group owner list --group $group --query "[?id=='$ownerId'].id" --output tsv
            if (-not $exists) {
                az ad group owner add --group $group --owner-object-id $ownerId
            }
        }
    }
}
