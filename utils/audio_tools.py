# FFmpeg Equalizer Presets configuration

EQ_PRESETS = {
    "normal": "",
    "bass": "equalizer=f=60:width_type=h:width=50:g=10,equalizer=f=120:width_type=h:width=100:g=5",
    "vocal": "equalizer=f=3000:width_type=h:width=2000:g=6",
    "rock": "equalizer=f=100:width_type=h:width=100:g=5,equalizer=f=1000:width_type=h:width=1000:g=-3,equalizer=f=8000:width_type=h:width=3000:g=6"
}

def get_ffmpeg_args(preset: str) -> list:
    """Returns the FFmpeg arguments to apply the preset if it exists and is not normal."""
    preset = preset.lower() if preset else "normal"
    if preset in EQ_PRESETS and EQ_PRESETS[preset]:
        return ["-af", EQ_PRESETS[preset]]
    return []
