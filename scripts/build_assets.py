{
  "name": "Flux RU",
  "device": "mi-band-11",
  "screen": { "width": 212, "height": 520 },
  "default_style": "gold",
  "styles": ["bronze", "silver", "gold"],
  "layout": {
    "bg": { "x": 0, "y": 0, "src": "assets/{style}/bg.png" },
    "weekday": { "x": 34, "y": 30, "src": "assets/{style}/weekdays/{index}.png" },
    "day": { "x": 86, "y": 30, "digits": "assets/{style}/small/{d}.png", "pad": 2 },
    "month": { "x": 122, "y": 30, "src": "assets/{style}/months/{index}.png" },
    "hour": { "x": 8, "y": 72, "digits": "assets/{style}/digits/{d}.png", "gap": 2 },
    "colon": { "x": 98, "y": 72, "src": "assets/{style}/digits/colon.png" },
    "minute": { "x": 116, "y": 72, "digits": "assets/{style}/digits/{d}.png", "gap": 2 }
  },
  "complication": {
    "box": { "x": 72, "y": 408, "w": 68, "h": 68 },
    "default": "hr",
    "slots": [
      { "id": "hr", "source": "heart_rate", "label": "assets/{style}/labels/hr.png" },
      { "id": "sleep", "source": "sleep_hours", "label": "assets/{style}/labels/sleep.png" },
      { "id": "steps", "source": "steps", "label": "assets/{style}/labels/steps.png" },
      { "id": "battery", "source": "battery", "label": "assets/{style}/labels/battery.png" },
      { "id": "torch", "action": "flashlight", "label": "assets/{style}/labels/torch.png" }
    ]
  },
  "aod": {
    "hour": { "x": 8, "y": 72, "digits": "assets/aod/{d}.png", "gap": 2 },
    "colon": { "x": 98, "y": 72, "src": "assets/aod/colon.png" },
    "minute": { "x": 116, "y": 72, "digits": "assets/aod/{d}.png", "gap": 2 }
  }
}
