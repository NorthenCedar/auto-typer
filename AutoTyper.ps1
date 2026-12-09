#Requires -Version 5.1
# 纯 PowerShell + WinForms 模拟打字工具（无 exe/dll 编译，纯系统内置签名组件）

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

[System.Windows.Forms.Application]::EnableVisualStyles()

function ConvertTo-SendKeysChar {
    param([char]$Ch)
    switch ($Ch) {
        "`n" { return "{ENTER}" }
        "`t" { return "{TAB}" }
        "+"  { return "{+}" }
        "^"  { return "{^}" }
        "%"  { return "{%}" }
        "~"  { return "{~}" }
        "("  { return "{(}" }
        ")"  { return "{)}" }
        "{"  { return "{{}" }
        "}"  { return "{}}" }
        "["  { return "{[}" }
        "]"  { return "{]}" }
        default { return [string]$Ch }
    }
}

# 主窗口
$form = New-Object System.Windows.Forms.Form
$form.Text = "模拟打字工具（纯脚本版 · 零依赖）"
$form.ClientSize = New-Object System.Drawing.Size(680, 510)
$form.MinimumSize = New-Object System.Drawing.Size(600, 440)
$form.StartPosition = [System.Windows.Forms.FormStartPosition]::CenterScreen
$form.Font = New-Object System.Drawing.Font("Microsoft YaHei UI", 9.5)
$form.BackColor = [System.Drawing.Color]::FromArgb(248, 249, 250)

$root = New-Object System.Windows.Forms.TableLayoutPanel
$root.Dock = [System.Windows.Forms.DockStyle]::Fill
$root.Padding = New-Object System.Windows.Forms.Padding(14, 12, 14, 12)
$root.ColumnCount = 1
$root.RowCount = 5
[void]$root.RowStyles.Add((New-Object System.Windows.Forms.RowStyle([System.Windows.Forms.SizeType]::AutoSize)))
[void]$root.RowStyles.Add((New-Object System.Windows.Forms.RowStyle([System.Windows.Forms.SizeType]::Percent, 100)))
[void]$root.RowStyles.Add((New-Object System.Windows.Forms.RowStyle([System.Windows.Forms.SizeType]::AutoSize)))
[void]$root.RowStyles.Add((New-Object System.Windows.Forms.RowStyle([System.Windows.Forms.SizeType]::AutoSize)))
[void]$root.RowStyles.Add((New-Object System.Windows.Forms.RowStyle([System.Windows.Forms.SizeType]::AutoSize)))
$form.Controls.Add($root)

# Row 0: 使用提示
$tipLabel = New-Object System.Windows.Forms.Label
$tipLabel.Text = "用法：把文章粘贴到下方文本框 -> 点「开始模拟打字」-> 在倒计时内用鼠标点一下目标输入框即可。`r`n提示：输入前建议把输入法切到英文状态，或保持当前焦点在目标输入框内；需要中止请点「停止」。"
$tipLabel.AutoSize = $true
$tipLabel.ForeColor = [System.Drawing.Color]::FromArgb(60, 60, 60)
$tipLabel.Margin = New-Object System.Windows.Forms.Padding(0, 0, 0, 8)
$root.Controls.Add($tipLabel, 0, 0)

# Row 1: 文本编辑框
$textBox = New-Object System.Windows.Forms.TextBox
$textBox.Multiline = $true
$textBox.ScrollBars = [System.Windows.Forms.ScrollBars]::Vertical
$textBox.AcceptsReturn = $true
$textBox.AcceptsTab = $true
$textBox.MaxLength = 0
$textBox.Dock = [System.Windows.Forms.DockStyle]::Fill
$textBox.Font = New-Object System.Drawing.Font("Microsoft YaHei UI", 10.5)
$root.Controls.Add($textBox, 0, 1)

# Row 2: 字数与快捷按钮
$barPanel = New-Object System.Windows.Forms.Panel
$barPanel.Dock = [System.Windows.Forms.DockStyle]::Fill
$barPanel.Height = 36
$barPanel.Margin = New-Object System.Windows.Forms.Padding(0, 6, 0, 2)

$countLabel = New-Object System.Windows.Forms.Label
$countLabel.Text = "当前字数：0"
$countLabel.AutoSize = $true
$countLabel.Location = New-Object System.Drawing.Point(0, 9)
$barPanel.Controls.Add($countLabel)

$pasteButton = New-Object System.Windows.Forms.Button
$pasteButton.Text = "从剪贴板粘贴"
$pasteButton.Width = 115
$pasteButton.Height = 28
$pasteButton.Anchor = [System.Windows.Forms.AnchorStyles]::Top -bor [System.Windows.Forms.AnchorStyles]::Right
$pasteButton.Location = New-Object System.Drawing.Point(($barPanel.Width - 115), 4)
$barPanel.Controls.Add($pasteButton)

$clearButton = New-Object System.Windows.Forms.Button
$clearButton.Text = "清空内容"
$clearButton.Width = 90
$clearButton.Height = 28
$clearButton.Anchor = [System.Windows.Forms.AnchorStyles]::Top -bor [System.Windows.Forms.AnchorStyles]::Right
$clearButton.Location = New-Object System.Drawing.Point(($barPanel.Width - 213), 4)
$barPanel.Controls.Add($clearButton)

$root.Controls.Add($barPanel, 0, 2)

# Row 3: 参数设置
$optPanel = New-Object System.Windows.Forms.FlowLayoutPanel
$optPanel.Dock = [System.Windows.Forms.DockStyle]::Fill
$optPanel.AutoSize = $true
$optPanel.WrapContents = $true
$optPanel.Margin = New-Object System.Windows.Forms.Padding(0, 4, 0, 8)

$delayLbl = New-Object System.Windows.Forms.Label
$delayLbl.Text = "开始前倒计时(秒)："
$delayLbl.AutoSize = $true
$delayLbl.Margin = New-Object System.Windows.Forms.Padding(0, 6, 2, 0)
$optPanel.Controls.Add($delayLbl)

$delayInput = New-Object System.Windows.Forms.NumericUpDown
$delayInput.Minimum = 1
$delayInput.Maximum = 30
$delayInput.Value = 3
$delayInput.Width = 56
$delayInput.Margin = New-Object System.Windows.Forms.Padding(0, 3, 14, 0)
$optPanel.Controls.Add($delayInput)

$intervalLbl = New-Object System.Windows.Forms.Label
$intervalLbl.Text = "每字间隔(毫秒)："
$intervalLbl.AutoSize = $true
$intervalLbl.Margin = New-Object System.Windows.Forms.Padding(0, 6, 2, 0)
$optPanel.Controls.Add($intervalLbl)

$intervalInput = New-Object System.Windows.Forms.NumericUpDown
$intervalInput.Minimum = 5
$intervalInput.Maximum = 500
$intervalInput.Increment = 5
$intervalInput.Value = 30
$intervalInput.Width = 64
$intervalInput.Margin = New-Object System.Windows.Forms.Padding(0, 3, 14, 0)
$optPanel.Controls.Add($intervalInput)

$jitterCheck = New-Object System.Windows.Forms.CheckBox
$jitterCheck.Text = "随机微抖动(更像真人)"
$jitterCheck.Checked = $true
$jitterCheck.AutoSize = $true
$jitterCheck.Margin = New-Object System.Windows.Forms.Padding(0, 5, 12, 0)
$optPanel.Controls.Add($jitterCheck)

$topmostCheck = New-Object System.Windows.Forms.CheckBox
$topmostCheck.Text = "窗口置顶"
$topmostCheck.AutoSize = $true
$topmostCheck.Margin = New-Object System.Windows.Forms.Padding(0, 5, 0, 0)
$optPanel.Controls.Add($topmostCheck)

$root.Controls.Add($optPanel, 0, 3)

# Row 4: 底部按钮与状态
$footerPanel = New-Object System.Windows.Forms.Panel
$footerPanel.Dock = [System.Windows.Forms.DockStyle]::Fill
$footerPanel.Height = 40
$footerPanel.Margin = New-Object System.Windows.Forms.Padding(0, 4, 0, 0)

$startButton = New-Object System.Windows.Forms.Button
$startButton.Text = "开始模拟打字"
$startButton.Width = 136
$startButton.Height = 34
$startButton.Location = New-Object System.Drawing.Point(0, 3)
$startButton.BackColor = [System.Drawing.Color]::FromArgb(22, 119, 255)
$startButton.ForeColor = [System.Drawing.Color]::White
$startButton.FlatStyle = [System.Windows.Forms.FlatStyle]::Flat
$startButton.FlatAppearance.BorderSize = 0
$startButton.Font = New-Object System.Drawing.Font("Microsoft YaHei UI", 9.5, [System.Drawing.FontStyle]::Bold)
$footerPanel.Controls.Add($startButton)

$stopButton = New-Object System.Windows.Forms.Button
$stopButton.Text = "停止"
$stopButton.Width = 96
$stopButton.Height = 34
$stopButton.Location = New-Object System.Drawing.Point(146, 3)
$stopButton.Enabled = $false
$footerPanel.Controls.Add($stopButton)

$statusLabel = New-Object System.Windows.Forms.Label
$statusLabel.Text = "就绪"
$statusLabel.AutoSize = $false
$statusLabel.TextAlign = [System.Drawing.ContentAlignment]::MiddleRight
$statusLabel.ForeColor = [System.Drawing.Color]::FromArgb(90, 90, 90)
$statusLabel.Anchor = [System.Windows.Forms.AnchorStyles]::Top -bor [System.Windows.Forms.AnchorStyles]::Left -bor [System.Windows.Forms.AnchorStyles]::Right
$statusLabel.Location = New-Object System.Drawing.Point(252, 3)
$statusLabel.Size = New-Object System.Drawing.Size(($footerPanel.Width - 252), 34)
$footerPanel.Controls.Add($statusLabel)

$root.Controls.Add($footerPanel, 0, 4)

# 运行状态变量
$state = [hashtable]::Synchronized(@{
    Phase       = "idle"   # idle | countdown | typing
    RemainingMs = 0
    Chars       = @()
    Index       = 0
    BaseMs      = 30
    UseJitter   = $true
    Rng         = New-Object System.Random
})

$timer = New-Object System.Windows.Forms.Timer

function Set-RunningState {
    param([bool]$Running)
    $startButton.Enabled = -not $Running
    $stopButton.Enabled = $Running
    $textBox.ReadOnly = $Running
    $pasteButton.Enabled = -not $Running
    $clearButton.Enabled = -not $Running
    $delayInput.Enabled = -not $Running
    $intervalInput.Enabled = -not $Running
    $jitterCheck.Enabled = -not $Running
}

function Update-CharCount {
    $norm = $textBox.Text.Replace("`r`n", "`n").Replace("`r", "`n")
    $countLabel.Text = "当前字数：$($norm.Length)"
}

$textBox.Add_TextChanged({ Update-CharCount })
$textBox.Add_KeyDown({
    param($s, $e)
    if ($e.Control -and $e.KeyCode -eq [System.Windows.Forms.Keys]::A) {
        $textBox.SelectAll()
        $e.SuppressKeyPress = $true
    }
})

$topmostCheck.Add_CheckedChanged({
    $form.TopMost = $topmostCheck.Checked
})

$pasteButton.Add_Click({
    try {
        if ([System.Windows.Forms.Clipboard]::ContainsText()) {
            $textBox.Text = [System.Windows.Forms.Clipboard]::GetText()
            Update-CharCount
        } else {
            [System.Windows.Forms.MessageBox]::Show("剪贴板里当前没有文本内容。", "提示", "OK", "Information") | Out-Null
        }
    } catch {
        [System.Windows.Forms.MessageBox]::Show("读取剪贴板失败：$($_.Exception.Message)", "错误", "OK", "Error") | Out-Null
    }
})

$clearButton.Add_Click({
    $textBox.Clear()
    Update-CharCount
})

$startButton.Add_Click({
    if ([string]::IsNullOrEmpty($textBox.Text)) {
        [System.Windows.Forms.MessageBox]::Show("请先输入或粘贴需要打字的文本内容。", "提示", "OK", "Warning") | Out-Null
        return
    }
    $norm = $textBox.Text.Replace("`r`n", "`n").Replace("`r", "`n")
    $state.Chars = $norm.ToCharArray()
    $state.Index = 0
    $state.RemainingMs = [int]$delayInput.Value * 1000
    $state.BaseMs = [int]$intervalInput.Value
    $state.UseJitter = $jitterCheck.Checked
    $state.Phase = "countdown"

    Set-RunningState $true
    $statusLabel.Text = ("请在 {0:0.0} 秒内点击目标文本框..." -f ($state.RemainingMs / 1000.0))
    $timer.Interval = 100
    $timer.Start()
})

$stopButton.Add_Click({
    $timer.Stop()
    if ($state.Phase -eq "typing") {
        $statusLabel.Text = "已中止（已输入 $($state.Index)/$($state.Chars.Length) 字）"
    } else {
        $statusLabel.Text = "已取消"
    }
    $state.Phase = "idle"
    Set-RunningState $false
})

$timer.Add_Tick({
    if ($state.Phase -eq "countdown") {
        $state.RemainingMs -= 100
        if ($state.RemainingMs -le 0) {
            $state.Phase = "typing"
            $timer.Interval = [Math]::Max(5, $state.BaseMs)
            $statusLabel.Text = "正在输入：0/$($state.Chars.Length) 字"
        } else {
            $statusLabel.Text = ("请在 {0:0.0} 秒内点击目标文本框..." -f ($state.RemainingMs / 1000.0))
        }
        return
    }

    if ($state.Phase -eq "typing") {
        $total = $state.Chars.Length
        if ($state.Index -ge $total) {
            $timer.Stop()
            $state.Phase = "idle"
            $statusLabel.Text = "输入完成！共 $total 字"
            Set-RunningState $false
            return
        }

        $ch = $state.Chars[$state.Index]
        $token = ConvertTo-SendKeysChar -Ch $ch
        try {
            [System.Windows.Forms.SendKeys]::SendWait($token)
        } catch {
            # 忽略偶发按键发送异常，继续后续字符
        }

        $state.Index++
        if (($state.Index % 5 -eq 0) -or ($state.Index -eq $total)) {
            $statusLabel.Text = "正在输入：$($state.Index)/$total 字"
        }

        if ($state.Index -ge $total) {
            $timer.Stop()
            $state.Phase = "idle"
            $statusLabel.Text = "输入完成！共 $total 字"
            Set-RunningState $false
            return
        }

        if ($state.UseJitter) {
            $factor = 0.7 + ($state.Rng.NextDouble() * 0.65)
            $timer.Interval = [Math]::Max(5, [int]($state.BaseMs * $factor))
        } else {
            $timer.Interval = [Math]::Max(5, $state.BaseMs)
        }
    }
})

$form.Add_FormClosing({
    $timer.Stop()
    $state.Phase = "idle"
})

[void]$form.ShowDialog()
$timer.Dispose()
$form.Dispose()
[Environment]::Exit(0)
