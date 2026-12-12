return function(theme, mode)
    local dir = SCRIPT_PATH or ""

    local root = lvgl.Object(nil, {
        w = 212, h = 520,
        bg_color = 0x000000, bg_opa = lvgl.OPA(100),
        border_width = 0, pad_all = 0,
    })

    local bg_img = root:Image({ x = 0, y = 12, src = dir .. theme .. "_bg.png" })

    local wd_img = root:Image({ x = 24, y = 48, src = dir .. theme .. "_wd6.png" })
    local d1_img = root:Image({ x = 78, y = 48, src = dir .. theme .. "_dt1.png" })
    local d2_img = root:Image({ x = 94, y = 48, src = dir .. theme .. "_dt2.png" })
    local mo_img = root:Image({ x = 116, y = 48, src = dir .. theme .. "_mo12.png" })

    local h1 = root:Image({ x = 4, y = 78, src = dir .. theme .. "_d1.png" })
    local h2 = root:Image({ x = 52, y = 78, src = dir .. theme .. "_d2.png" })
    local colon = root:Image({ x = 100, y = 78, src = dir .. theme .. "_colon.png" })
    local m1 = root:Image({ x = 113, y = 78, src = dir .. theme .. "_d0.png" })
    local m2 = root:Image({ x = 161, y = 78, src = dir .. theme .. "_d0.png" })

    local ico_img = root:Image({ x = 94, y = 406, src = dir .. theme .. "_ico_" .. mode .. ".png" })

    local v_imgs = {
        root:Image({ x = 66, y = 432, src = dir .. "empty.png" }),
        root:Image({ x = 82, y = 432, src = dir .. "empty.png" }),
        root:Image({ x = 98, y = 432, src = dir .. "empty.png" }),
        root:Image({ x = 114, y = 432, src = dir .. "empty.png" }),
        root:Image({ x = 130, y = 432, src = dir .. "empty.png" }),
    }
    local lbl_img = root:Image({ x = 74, y = 468, src = dir .. theme .. "_lbl_" .. mode .. ".png" })

    local value_num = nil
    local val_dy = 12
    local cur_str = (mode == "steps") and "0" or "--"

    local TOPICS = {
        steps = { 0x0201, "health_step_count", "health_steps", "step_count" },
        hr = { 0x0301, "health_heart_rate", "health_hr", "heart_rate" },
        sleep = { 0x0401, "health_sleep_duration", "health_sleep", "sleep_duration" },
        battery = { 0x0501, "system_battery", "battery_level", "battery" },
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
        cur_str = str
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
                v_imgs[i]:set({ x = cur_x, y = 420 + val_dy, src = glyph_src(ch) })
                cur_x = cur_x + widths[i]
            else
                v_imgs[i]:set({ src = dir .. "empty.png" })
            end
        end
    end

    local function ease_out(p)
        if p <= 0 then return 0 end
        if p >= 1 then return 1 end
        local inv = 1 - p
        return 1 - inv * inv * inv
    end

    local anim_step = 0
    local anim_total = 8

    local function apply_intro(step)
        local p_main = ease_out(step / anim_total)
        local p_badge = ease_out((step - 1) / (anim_total - 1))

        local dy_main = math.floor((1 - p_main) * 16 + 0.5)
        local dy_badge = math.floor((1 - p_badge) * 12 + 0.5)
        val_dy = dy_badge

        wd_img:set({ y = 32 + dy_main })
        d1_img:set({ y = 32 + dy_main })
        d2_img:set({ y = 32 + dy_main })
        mo_img:set({ y = 32 + dy_main })

        h1:set({ y = 62 + dy_main })
        h2:set({ y = 62 + dy_main })
        colon:set({ y = 62 + dy_main })
        m1:set({ y = 62 + dy_main })
        m2:set({ y = 62 + dy_main })

        bg_img:set({ y = dy_badge })
        ico_img:set({ y = 394 + dy_badge })
        lbl_img:set({ y = 456 + dy_badge })
        pcall(draw_value, cur_str)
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
    apply_intro(0)

    local intro_timer
    intro_timer = lvgl.Timer({
        period = 33,
        cb = function()
            anim_step = anim_step + 1
            apply_intro(anim_step)
            if anim_step >= anim_total and intro_timer and intro_timer.delete then
                pcall(intro_timer.delete, intro_timer)
                intro_timer = nil
            end
        end,
    })

    lvgl.Timer({ period = 1000, cb = refresh })
end
