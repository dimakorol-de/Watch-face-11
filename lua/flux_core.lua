return function(theme, mode)
    local dir = SCRIPT_PATH or ""
    local weekdays = { "ВС", "ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ" }
    local months = { "ЯНВ", "ФЕВ", "МАР", "АПР", "МАЙ", "ИЮН", "ИЮЛ", "АВГ", "СЕН", "ОКТ", "НОЯ", "ДЕК" }
    local date_colors = {
        bronze = 0xECC29C,
        silver = 0xF6F8FC,
        gold = 0xFFEAAA,
    }

    local root = lvgl.Object(nil, {
        w = 212, h = 520,
        bg_color = 0x000000, bg_opa = lvgl.OPA(100),
        border_width = 0, pad_all = 0,
    })

    local bg = root:Image({ x = 0, y = 0, src = dir .. theme .. "_bg.png" })
    local date_lbl = root:Label({
        x = 0, y = 30, w = 212, h = 28,
        text_align = lvgl.ALIGN.CENTER,
        text_color = date_colors[theme] or 0xFFEAAA,
    })

    local h1 = root:Image({ x = 8, y = 72 })
    local h2 = root:Image({ x = 54, y = 72 })
    local colon = root:Image({ x = 98, y = 72, src = dir .. theme .. "_colon.png" })
    local m1 = root:Image({ x = 116, y = 72 })
    local m2 = root:Image({ x = 162, y = 72 })

    local val_lbl = root:Label({
        x = 56, y = 414, w = 100, h = 34,
        text_align = lvgl.ALIGN.CENTER,
        text_color = 0xFFFFFF,
    })
    root:Image({ x = 74, y = 454, src = dir .. theme .. "_lbl_" .. mode .. ".png" })

    local function read_num(keys)
        if not dataman or not dataman.get then return nil end
        for _, k in ipairs(keys) do
            local ok, v = pcall(dataman.get, k)
            if ok and type(v) == "number" and v >= 0 and v < 0x7FFF0000 then
                return v
            end
        end
        return nil
    end

    local function metric_text()
        if mode == "hr" then
            local v = read_num({ "heartRate", "hr", "healthHeartRate" })
            return v and tostring(math.floor(v)) or "--"
        elseif mode == "sleep" then
            local v = read_num({ "sleepDuration", "sleepMinutes", "sleep" })
            if not v then return "--" end
            local mins = v > 24 and v or (v * 60)
            return string.format("%d:%02d", math.floor(mins / 60), math.floor(mins % 60))
        elseif mode == "steps" then
            local v = read_num({ "steps", "stepCount" })
            return v and tostring(math.floor(v)) or "0"
        else
            local v = read_num({ "battery", "batteryLevel", "soc" })
            return v and tostring(math.floor(v)) or "--"
        end
    end

    local function refresh()
        local now = os.date("*t")
        local wd = weekdays[now.wday] or "ПН"
        local mo = months[now.month] or "ЯНВ"
        date_lbl:set({ text = string.format("%s %d %s", wd, now.day, mo) })

        local hh = string.format("%02d", now.hour)
        local mm = string.format("%02d", now.min)
        bg:set({ src = dir .. theme .. "_bg.png" })
        colon:set({ src = dir .. theme .. "_colon.png" })
        h1:set({ src = dir .. theme .. "_d" .. hh:sub(1, 1) .. ".png" })
        h2:set({ src = dir .. theme .. "_d" .. hh:sub(2, 2) .. ".png" })
        m1:set({ src = dir .. theme .. "_d" .. mm:sub(1, 1) .. ".png" })
        m2:set({ src = dir .. theme .. "_d" .. mm:sub(2, 2) .. ".png" })
        val_lbl:set({ text = metric_text() })
    end

    refresh()
    lvgl.Timer({ period = 1000, cb = refresh })
end
