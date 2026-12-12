return function(theme, mode)
    local dir = SCRIPT_PATH or ""

    local root = lvgl.Object(nil, {
        w = 212, h = 520,
        bg_color = 0x000000, bg_opa = lvgl.OPA(100),
        border_width = 0, pad_all = 0,
    })

    root:Image({ x = 0, y = 0, src = dir .. theme .. "_bg.png" })

    local wd_img = root:Image({ x = 28, y = 44, src = dir .. theme .. "_wd6.png" })
    local d1_img = root:Image({ x = 80, y = 44, src = dir .. theme .. "_s1.png" })
    local d2_img = root:Image({ x = 96, y = 44, src = dir .. theme .. "_s2.png" })
    local mo_img = root:Image({ x = 118, y = 44, src = dir .. theme .. "_mo12.png" })

    local h1 = root:Image({ x = 8, y = 84, src = dir .. theme .. "_d1.png" })
    local h2 = root:Image({ x = 54, y = 84, src = dir .. theme .. "_d1.png" })
    root:Image({ x = 98, y = 84, src = dir .. theme .. "_colon.png" })
    local m1 = root:Image({ x = 116, y = 84, src = dir .. theme .. "_d5.png" })
    local m2 = root:Image({ x = 162, y = 84, src = dir .. theme .. "_d3.png" })

    root:Image({ x = 94, y = 404, src = dir .. theme .. "_ico_" .. mode .. ".png" })

    local v_imgs = {
        root:Image({ x = 66, y = 428, src = dir .. "empty.png" }),
        root:Image({ x = 82, y = 428, src = dir .. "empty.png" }),
        root:Image({ x = 98, y = 428, src = dir .. "empty.png" }),
        root:Image({ x = 114, y = 428, src = dir .. "empty.png" }),
        root:Image({ x = 130, y = 428, src = dir .. "empty.png" }),
    }
    root:Image({ x = 74, y = 460, src = dir .. theme .. "_lbl_" .. mode .. ".png" })

    local cache = { hr = nil, sleep = nil, steps = nil, battery = nil }

    local function try_subscribe(topic, bucket)
        if not dataman or not dataman.subscribe then return end
        pcall(dataman.subscribe, topic, function(val)
            if type(val) == "number" and val >= 0 and val < 0x7FFF0000 then
                cache[bucket] = val
            elseif type(val) == "table" then
                local n = val.value or val.steps or val.hr or val.heartRate or val.battery or val.duration
                if type(n) == "number" and n >= 0 and n < 0x7FFF0000 then
                    cache[bucket] = n
                end
            end
        end)
    end

    try_subscribe("healthHeartRate", "hr")
    try_subscribe("heartRate", "hr")
    try_subscribe("healthStepCount", "steps")
    try_subscribe("steps", "steps")
    try_subscribe("healthSleepDuration", "sleep")
    try_subscribe("sleepDuration", "sleep")
    try_subscribe("systemBattery", "battery")
    try_subscribe("battery", "battery")

    local function read_num(keys, bucket)
        if cache[bucket] ~= nil then return cache[bucket] end
        if dataman and dataman.get then
            for _, k in ipairs(keys) do
                local ok, v = pcall(dataman.get, k)
                if ok and type(v) == "number" and v >= 0 and v < 0x7FFF0000 then
                    return v
                end
            end
        end
        return nil
    end

    local function metric_text()
        if mode == "hr" then
            local v = read_num({ "healthHeartRate", "heartRate", "hr" }, "hr")
            return v and tostring(math.floor(v)) or "--"
        elseif mode == "sleep" then
            local v = read_num({ "healthSleepDuration", "sleepDuration", "sleepMinutes", "sleep" }, "sleep")
            if not v then return "--" end
            local hrs = v > 24 and (v / 60.0) or v
            return string.format("%.1f", hrs)
        elseif mode == "steps" then
            local v = read_num({ "healthStepCount", "steps", "stepCount" }, "steps")
            return v and tostring(math.floor(v)) or "0"
        else
            local v = read_num({ "systemBattery", "battery", "batteryLevel", "soc" }, "battery")
            return v and tostring(math.floor(v)) or "--"
        end
    end

    local function glyph_src(ch)
        if ch == "." then return dir .. theme .. "_sdot.png" end
        if ch == "-" then return dir .. theme .. "_sdash.png" end
        return dir .. theme .. "_s" .. ch .. ".png"
    end

    local function draw_value(str)
        if #str > 5 then str = str:sub(1, 5) end
        local widths = {}
        local total_w = 0
        for i = 1, #str do
            local ch = str:sub(i, i)
            local w = (ch == ".") and 8 or 15
            widths[i] = w
            total_w = total_w + w
        end
        local cur_x = math.floor(106 - total_w / 2)
        for i = 1, 5 do
            if i <= #str then
                local ch = str:sub(i, i)
                v_imgs[i]:set({ x = cur_x, y = 428, src = glyph_src(ch) })
                cur_x = cur_x + widths[i]
            else
                v_imgs[i]:set({ src = dir .. "empty.png" })
            end
        end
    end

    local function refresh()
        local ok, now = pcall(os.date, "*t")
        if ok and type(now) == "table" then
            local wd_idx = (now.wday or 1) - 1
            local dd = string.format("%02d", now.day or 1)
            local mo = now.month or 1
            wd_img:set({ src = dir .. theme .. "_wd" .. wd_idx .. ".png" })
            d1_img:set({ src = dir .. theme .. "_s" .. dd:sub(1, 1) .. ".png" })
            d2_img:set({ src = dir .. theme .. "_s" .. dd:sub(2, 2) .. ".png" })
            mo_img:set({ src = dir .. theme .. "_mo" .. mo .. ".png" })

            local hh = string.format("%02d", now.hour or 0)
            local mm = string.format("%02d", now.min or 0)
            h1:set({ src = dir .. theme .. "_d" .. hh:sub(1, 1) .. ".png" })
            h2:set({ src = dir .. theme .. "_d" .. hh:sub(2, 2) .. ".png" })
            m1:set({ src = dir .. theme .. "_d" .. mm:sub(1, 1) .. ".png" })
            m2:set({ src = dir .. theme .. "_d" .. mm:sub(2, 2) .. ".png" })
        end

        pcall(function()
            draw_value(metric_text())
        end)
    end

    refresh()
    lvgl.Timer({ period = 1000, cb = refresh })
end
