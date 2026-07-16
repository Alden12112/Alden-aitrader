Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$PackageDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ConfigPath = Join-Path $PackageDir "config.json"
$StatusPath = Join-Path $PackageDir "status.json"
$StartScript = Join-Path $PackageDir "Start-MT5AutoTrader.ps1"
$StopScript = Join-Path $PackageDir "Stop-MT5AutoTrader.ps1"
$LogDir = Join-Path $PackageDir "logs"

function Read-Config {
  if (!(Test-Path $ConfigPath)) {
    throw "config.json not found: $ConfigPath"
  }
  return Get-Content -Raw $ConfigPath | ConvertFrom-Json
}

function Write-ConfigFromUi {
  $config = Read-Config
  $config.symbol = $symbolBox.Text.Trim()
  $config.volume = [double]$volumeBox.Value
  $config.sl_price_distance = [double]$slBox.Value
  $config.tp_price_distance = [double]$tpBox.Value
  $config.max_bot_positions = [int]$maxPosBox.Value
  $config.poll_seconds = [int]$pollBox.Value
  $config.dry_run = [bool]$dryRunBox.Checked
  $json = $config | ConvertTo-Json -Depth 8
  [System.IO.File]::WriteAllText($ConfigPath, $json, (New-Object System.Text.UTF8Encoding($false)))
}

function Load-ConfigToUi {
  $config = Read-Config
  $symbolBox.Text = [string]$config.symbol
  $volumeBox.Value = [decimal]$config.volume
  $slBox.Value = [decimal]$config.sl_price_distance
  $tpBox.Value = [decimal]$config.tp_price_distance
  $maxPosBox.Value = [decimal]$config.max_bot_positions
  $pollBox.Value = [decimal]$config.poll_seconds
  $dryRunBox.Checked = [bool]$config.dry_run
}

function Get-StatusText {
  $lines = New-Object System.Collections.Generic.List[string]
  $lines.Add("Folder: $PackageDir")
  if (Test-Path $StatusPath) {
    $status = Get-Content -Raw $StatusPath | ConvertFrom-Json
    $lines.Add("Updated: $($status.updated_at)")
    $lines.Add("Running: $($status.running)")
    $lines.Add("Account: $($status.login) / $($status.server)")
    $lines.Add("Symbol: $($status.symbol)")
    $lines.Add("Lots: $($status.volume)")
    $lines.Add("Bot positions: $($status.bot_positions)")
    $lines.Add("Signal: $($status.signal)")
    $lines.Add("Reason: $($status.reason)")
    $lines.Add("Bid/Ask: $($status.bid) / $($status.ask)")
    $lines.Add("Next order allowed: $($status.next_allowed_order_time)")
  } else {
    $lines.Add("No status.json yet. Start the bot once to create it.")
  }

  if (Test-Path $LogDir) {
    $latest = Get-ChildItem $LogDir -Filter '*.log' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($latest) {
      $lines.Add("")
      $lines.Add("Latest log: $($latest.Name)")
      $lines.AddRange([string[]](Get-Content $latest.FullName -Tail 8))
    }
  }
  return ($lines -join [Environment]::NewLine)
}

function Refresh-Status {
  try {
    $statusText.Text = Get-StatusText
  } catch {
    $statusText.Text = "Status read failed: $($_.Exception.Message)"
  }
}

function Start-Bot {
  try {
    Write-ConfigFromUi
    Start-Process -FilePath "powershell.exe" -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$StartScript`"" -WorkingDirectory $PackageDir
    Start-Sleep -Milliseconds 700
    Refresh-Status
  } catch {
    [System.Windows.Forms.MessageBox]::Show("Start failed: $($_.Exception.Message)", "MT5 Auto Trader", "OK", "Error") | Out-Null
  }
}

function Stop-Bot {
  try {
    & powershell.exe -ExecutionPolicy Bypass -File $StopScript | Out-Null
    Start-Sleep -Milliseconds 700
    Refresh-Status
  } catch {
    [System.Windows.Forms.MessageBox]::Show("Stop failed: $($_.Exception.Message)", "MT5 Auto Trader", "OK", "Error") | Out-Null
  }
}

$form = New-Object System.Windows.Forms.Form
$form.Text = "MT5 Auto Trader Control Panel"
$form.StartPosition = "CenterScreen"
$form.Size = New-Object System.Drawing.Size(720, 620)
$form.MinimumSize = New-Object System.Drawing.Size(680, 560)
$form.Font = New-Object System.Drawing.Font("Segoe UI", 10)

$title = New-Object System.Windows.Forms.Label
$title.Text = "MT5 Demo Auto Trader"
$title.Font = New-Object System.Drawing.Font("Segoe UI", 16, [System.Drawing.FontStyle]::Bold)
$title.AutoSize = $true
$title.Location = New-Object System.Drawing.Point(18, 16)
$form.Controls.Add($title)

$demoLabel = New-Object System.Windows.Forms.Label
$demoLabel.Text = "Demo account only. Settings are saved to config.json."
$demoLabel.AutoSize = $true
$demoLabel.Location = New-Object System.Drawing.Point(22, 54)
$form.Controls.Add($demoLabel)

function Add-Label($text, $x, $y) {
  $label = New-Object System.Windows.Forms.Label
  $label.Text = $text
  $label.AutoSize = $true
  $label.Location = New-Object System.Drawing.Point($x, $y)
  $form.Controls.Add($label)
  return $label
}

Add-Label "Symbol" 24 96 | Out-Null
$symbolBox = New-Object System.Windows.Forms.TextBox
$symbolBox.Location = New-Object System.Drawing.Point(120, 92)
$symbolBox.Size = New-Object System.Drawing.Size(120, 28)
$form.Controls.Add($symbolBox)

Add-Label "Lots" 270 96 | Out-Null
$volumeBox = New-Object System.Windows.Forms.NumericUpDown
$volumeBox.Location = New-Object System.Drawing.Point(340, 92)
$volumeBox.Size = New-Object System.Drawing.Size(110, 28)
$volumeBox.DecimalPlaces = 2
$volumeBox.Increment = 0.01
$volumeBox.Minimum = 0.01
$volumeBox.Maximum = 100
$form.Controls.Add($volumeBox)

Add-Label "Max positions" 480 96 | Out-Null
$maxPosBox = New-Object System.Windows.Forms.NumericUpDown
$maxPosBox.Location = New-Object System.Drawing.Point(580, 92)
$maxPosBox.Size = New-Object System.Drawing.Size(90, 28)
$maxPosBox.Minimum = 1
$maxPosBox.Maximum = 20
$form.Controls.Add($maxPosBox)

Add-Label "SL distance" 24 138 | Out-Null
$slBox = New-Object System.Windows.Forms.NumericUpDown
$slBox.Location = New-Object System.Drawing.Point(120, 134)
$slBox.Size = New-Object System.Drawing.Size(120, 28)
$slBox.DecimalPlaces = 2
$slBox.Increment = 0.10
$slBox.Minimum = 0.10
$slBox.Maximum = 500
$form.Controls.Add($slBox)

Add-Label "TP distance" 270 138 | Out-Null
$tpBox = New-Object System.Windows.Forms.NumericUpDown
$tpBox.Location = New-Object System.Drawing.Point(340, 134)
$tpBox.Size = New-Object System.Drawing.Size(110, 28)
$tpBox.DecimalPlaces = 2
$tpBox.Increment = 0.10
$tpBox.Minimum = 0.10
$tpBox.Maximum = 1000
$form.Controls.Add($tpBox)

Add-Label "Poll seconds" 480 138 | Out-Null
$pollBox = New-Object System.Windows.Forms.NumericUpDown
$pollBox.Location = New-Object System.Drawing.Point(580, 134)
$pollBox.Size = New-Object System.Drawing.Size(90, 28)
$pollBox.Minimum = 10
$pollBox.Maximum = 3600
$form.Controls.Add($pollBox)

$dryRunBox = New-Object System.Windows.Forms.CheckBox
$dryRunBox.Text = "Dry run, do not send real demo orders"
$dryRunBox.AutoSize = $true
$dryRunBox.Location = New-Object System.Drawing.Point(24, 178)
$form.Controls.Add($dryRunBox)

$saveButton = New-Object System.Windows.Forms.Button
$saveButton.Text = "Save"
$saveButton.Location = New-Object System.Drawing.Point(24, 220)
$saveButton.Size = New-Object System.Drawing.Size(120, 38)
$saveButton.Add_Click({
  try {
    Write-ConfigFromUi
    Refresh-Status
    [System.Windows.Forms.MessageBox]::Show("Settings saved.", "MT5 Auto Trader", "OK", "Information") | Out-Null
  } catch {
    [System.Windows.Forms.MessageBox]::Show("Save failed: $($_.Exception.Message)", "MT5 Auto Trader", "OK", "Error") | Out-Null
  }
})
$form.Controls.Add($saveButton)

$startButton = New-Object System.Windows.Forms.Button
$startButton.Text = "Start"
$startButton.Location = New-Object System.Drawing.Point(160, 220)
$startButton.Size = New-Object System.Drawing.Size(120, 38)
$startButton.Add_Click({ Start-Bot })
$form.Controls.Add($startButton)

$stopButton = New-Object System.Windows.Forms.Button
$stopButton.Text = "Stop"
$stopButton.Location = New-Object System.Drawing.Point(296, 220)
$stopButton.Size = New-Object System.Drawing.Size(120, 38)
$stopButton.Add_Click({ Stop-Bot })
$form.Controls.Add($stopButton)

$refreshButton = New-Object System.Windows.Forms.Button
$refreshButton.Text = "Refresh"
$refreshButton.Location = New-Object System.Drawing.Point(432, 220)
$refreshButton.Size = New-Object System.Drawing.Size(120, 38)
$refreshButton.Add_Click({ Refresh-Status })
$form.Controls.Add($refreshButton)

$openFolderButton = New-Object System.Windows.Forms.Button
$openFolderButton.Text = "Open Folder"
$openFolderButton.Location = New-Object System.Drawing.Point(568, 220)
$openFolderButton.Size = New-Object System.Drawing.Size(120, 38)
$openFolderButton.Add_Click({ Start-Process explorer.exe $PackageDir })
$form.Controls.Add($openFolderButton)

$statusText = New-Object System.Windows.Forms.TextBox
$statusText.Location = New-Object System.Drawing.Point(24, 280)
$statusText.Size = New-Object System.Drawing.Size(664, 280)
$statusText.Multiline = $true
$statusText.ScrollBars = "Vertical"
$statusText.ReadOnly = $true
$statusText.Font = New-Object System.Drawing.Font("Consolas", 9)
$form.Controls.Add($statusText)

try {
  Load-ConfigToUi
  Refresh-Status
} catch {
  $statusText.Text = "Startup failed: $($_.Exception.Message)"
}

[void]$form.ShowDialog()
