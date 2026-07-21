param(
    [string]$ProjectPath = ""
)

$config = Get-Content "C:\StudioIA\config.json" | ConvertFrom-Json

function Log($msg, $color="Cyan") {
    $date = Get-Date -Format "HH:mm:ss"
    Write-Host "[$date] $msg" -ForegroundColor $color
}

function Verifier($label, $test) {
    if ($test) {
        Log "  [OK] $label" "Green"
        return $true
    } else {
        Log "  [MANQUANT] $label" "Red"
        return $false
    }
}

Log "============================================" "Yellow"
Log "   DIAGNOSTIC StudioIA" "Yellow"
Log "============================================" "Yellow"

# 1. Verifier outils
Log "--- OUTILS ---" "White"
Verifier "Ollama" (Get-Command ollama -ErrorAction SilentlyContinue)
Verifier "FFmpeg" (Test-Path $config.ffmpeg_path)
Verifier "Python" (Get-Command python -ErrorAction SilentlyContinue)
Verifier "Dossier projets" (Test-Path $config.projects_path)
Verifier "Dossier assets" (Test-Path $config.assets_path)

# 2. Verifier projet en cours
Log "--- PROJETS EN COURS ---" "White"

$projets = Get-ChildItem $config.projects_path -Directory | Sort-Object LastWriteTime -Descending

if ($projets.Count -eq 0) {
    Log "  Aucun projet trouve." "Gray"
} else {
    foreach ($p in $projets) {
        $pjson = "$($p.FullName)\project.json"
        if (Test-Path $pjson) {
            $pdata = Get-Content $pjson | ConvertFrom-Json
            if ($pdata.statut -eq "en_cours") {
                Log "  PROJET INCOMPLET : $($pdata.id)" "Yellow"
                Log "  Sujet : $($pdata.sujet)" "White"
                foreach ($etape in $pdata.etapes.PSObject.Properties) {
                    $couleur = if ($etape.Value -eq "termine") { "Green" } elseif ($etape.Value -eq "en_cours") { "Yellow" } else { "Gray" }
                    Log "    $($etape.Name) : $($etape.Value)" $couleur
                }

                $rep = Read-Host "Reprendre ce projet ? (o/n)"
                if ($rep -eq "o") {
                    Log "Reprise du projet $($pdata.id)..." "Green"
                    powershell -ExecutionPolicy Bypass -File "C:\StudioIA\main.ps1" -ProjectPath $p.FullName
                }
            } elseif ($pdata.statut -eq "termine") {
                Log "  [TERMINE] $($pdata.id) - $($pdata.sujet)" "Green"
            }
        }
    }
}

Log "============================================" "Yellow"
Log "   FIN DU DIAGNOSTIC" "Yellow"
Log "============================================" "Yellow"