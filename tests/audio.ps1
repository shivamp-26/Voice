Add-Type -AssemblyName System.Speech
New-Item -ItemType Directory -Path data/.cache -Force | Out-Null
$clips = @{question="What is the contact number?"; issue="My hostel fan is not working"; location="North Hall room five"; confirm="Yes please"}
foreach ($name in $clips.Keys) {
    $voice=New-Object System.Speech.Synthesis.SpeechSynthesizer
    $voice.SetOutputToWaveFile("$PWD\data\.cache\$name.wav")
    $voice.SpeakSsml("<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'><break time='1100ms'/>$($clips[$name])<break time='1800ms'/></speak>")
    $voice.Dispose()
}
