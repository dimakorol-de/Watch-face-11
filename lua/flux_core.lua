return function(theme, mode)
    local dir = SCRIPT_PATH or ""

    local root = lvgl.Object(nil, {
        w = 212, h = 520,
        bg_color = 0x000000, bg_opa = lvgl.OPA(100),
        border_width = 0, pad_all = 0,
    })

    root:Image({ x = 0, y = 0, src = dir .. theme .. "_bg.png" })

    local wd_img = root:Image({ x = 24, y = 46, src = dir .. theme .. "_wd6.png" })
    local d1_img = root:Image({ x = 78, y = 46, src = dir .. theme .. "_dt1.png" })
    local d2_img = root:Image({ x = 94, y = 46, src = dir .. theme .. "_dt2.png" })
    local mo_img = root:Image({ x = 116, y = 46, src = dir .. theme .. "_mo12.png" })

    local h1 = root:Image({ x = 4, y = 78, src = dir .. theme .. "_d1.png" })
    local h2 = root:Image({ x = 52, y = 78, src = dir .. theme .. "_d2.png" })
    root:Image({ x = 100, y = 78, src = dir .. theme .. "_colon.png" })
    local m1 = root:Image({ x = 113, y = 78, src = dir .. theme .. "_d0.png" })
    local m2 = root:Image({ x = 161, y = 78, src = dir .. theme .. "_d0.png" })

    root:Image({ x = 94, y = 403, src = dir .. theme .. "_ico_" .. mode .. ".png" })

    local v_imgs = {
        root:Image({ x = 66, y = 426, src = dir .. "empty.png" }),
        root:Image({ x = 82, y = 426, src = dir .. "empty.png" }),
        root:Image({ x = 98, y = 426, src = dir .. "empty.png" }),
        root:Image({ x = 114, y = 426, src = dir .. "empty.png" }),
        root:Image({ x = 130, y = 426, src = dir .. "empty.png" }),
    }
    root:Image({ x = 74, y = 458, src = dir .. theme .. "_lbl_" .. mode .. ".png" })

    local value_num = nil

    local TOPICS = {
        hr = {
            "health_heart_rate",
            "health_hr",
            "heart_rate",
            "healthHeartRate",
        },
        steps = {
            "health_step_count",
            "health_steps",
            "step_count",
            "healthStepCount",
        },
        sleep = {
            "health_sleep_duration",
            "health_sleep",
            "sleep_duration",
            "healthSleepDuration",
        },
        battery = {
            "system_battery",
            "battery_level",
            "battery",
            "systemBattery",
        },
    }

    local function extract_num(val)
        if type(val) == "number" and val >= 0 and val < 0x7FFF0000 then
            return val
        end
        if type(val) == "table" then
            for _, k in ipairs({
                "hr", "heart_rate", "heartRate",
                "steps", "step", "step_count",
                "duration", "total", "minutes", "sleep",
                "battery", "level", "soc", "percent",
                "value", "val", "current", "last",
            }) do
                local n = val[k]
                if type(n) == "number" and n >= 0 and n < 0x7FFF0000 then
                    return n
                end
            end
        end
        return nil
    end

    local function format_metric()
        if value_num == nil then
            return (mode == "steps") and "0" or "--"
        end
        if mode == "hr" then
            return value_num > 0 and tostring(math.floor(value_num)) or "--"
        elseif mode == "sleep" then
            if value_num <= 0 then return "--" end
            local hrs = value_num > 24 and (value_num / 60.0) or value_num
            return string.format("%.1f", hrs)
        elseif mode == "steps" then
            return tostring(math.floor(value_num))
        else
            return tostring(math.floor(value_num))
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
                v_imgs[i]:set({ x = cur_x, y = 426, src = glyph_src(ch) })
                cur_x = cur_x + widths[i]
            else
                v_imgs[i]:set({ src = dir .. "empty.png" })
            end
        end
    end

    if dataman then
        for _, topic in ipairs(TOPICS[mode] or {}) do
            if dataman.subscribe then
                pcall(dataman.subscribe, topic, function(val)
                    local n = extract_num(val)
                    if n ~= nil then
                        value_num = n
                        pcall(draw_value, format_metric())
                    end
                end)
            end
            if value_num == nil and dataman.get then
                local ok, val = pcall(dataman.get, topic)
                if ok then
                    local n = extract_num(val)
                    if n ~= nil and (mode ~= "hr" or n > 0) then
                        value_num = n
                    end
                end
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
            d1_img:set({ src = dir .. theme .. "_dt" .. dd:sub(1, 1) .. ".png" })
            d2_img:set({ src = dir .. theme .. "_dt" .. dd:sub(2, 2) .. ".png" })
            mo_img:set({ src = dir .. theme .. "_mo" .. mo .. ".png" })

            local hh = string.format("%02d", now.hour or 0)
            local mm = string.format("%02d", now.min or 0)
            h1:set({ src = dir .. theme .. "_d" .. hh:sub(1, 1) .. ".png" })
            h2:set({ src = dir .. theme .. "_d" .. hh:sub(2, 2) .. ".png" })
            m1:set({ src = dir .. theme .. "_d" .. mm:sub(1, 1) .. ".png" })
            m2:set({ src = dir .. theme .. "_d" .. mm:sub(2, 2) .. ".png" })
        end

        pcall(draw_value, format_metric())
    end

    refresh()
    lvgl.Timer({ period = 1000, cb = refresh })
end
