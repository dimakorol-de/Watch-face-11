-- flux_core.lua
-- Core rendering for Apple Watch Flux Pro inspired watchface on VelaOS (LVGL + dataman)

local core = {}

-- Helper to safely get dataman keys based on aero_core.lua standards
local function get_dataman_value(key, default)
    if dataman and type(dataman.get) == "function" then
        local val = dataman.get(key)
        if val ~= nil then return val end
    end
    return default
end

function core.init(theme_color, widget_type)
    -- Background
    local bg = lvgl.Object(lvgl.screen_active())
    bg:set_size(212, 520)
    bg:set_pos(0, 0)
    bg:set_style_bg_color(lvgl.color_hex(0x000000), 0)
    bg:set_style_border_width(0, 0)
    bg:set_style_pad_all(0, 0)

    -- 1. Top Date (Single line, centered, safe from bezel curve)
    -- Uses pre-rendered sprite: e.g., "date_sat_12_dec.png"
    local date_img = lvgl.Image(bg)
    date_img:set_src("assets/date_current.png")
    date_img:align(lvgl.ALIGN.TOP_MID, 0, 38)

    -- 2. Giant Time Digits (Centered baseline, exact proportions)
    -- Container to keep baseline perfectly aligned
    local time_cont = lvgl.Object(bg)
    time_cont:set_size(212, 220)
    time_cont:align(lvgl.ALIGN.CENTER, 0, -15)
    time_cont:set_style_bg_opa(0, 0)
    time_cont:set_style_border_width(0, 0)

    local h1 = lvgl.Image(time_cont)
    local h2 = lvgl.Image(time_cont)
    local colon = lvgl.Image(time_cont)
    local m1 = lvgl.Image(time_cont)
    local m2 = lvgl.Image(time_cont)

    -- Layout: width 212px -> 4 digits (~44px each) + colon (~16px) + gaps (~5px)
    h1:set_pos(5, 0)
    h2:set_pos(52, 0)
    colon:set_src("assets/colon_" .. theme_color .. ".png")
    colon:set_pos(98, 85) -- Centered on real digit height
    m1:set_pos(117, 0)
    m2:set_pos(164, 0)

    -- 3. Single Bottom Circular Widget
    local widget_cont = lvgl.Object(bg)
    widget_cont:set_size(110, 110)
    widget_cont:align(lvgl.ALIGN.BOTTOM_MID, 0, -45)
    widget_cont:set_style_bg_color(lvgl.color_hex(0x121214), 0) -- Dark subtle base
    widget_cont:set_style_radius(55, 0)
    widget_cont:set_style_border_width(0, 0)

    -- Metallic Ring Arc
    local ring = lvgl.Image(widget_cont)
    ring:set_src("assets/ring_" .. theme_color .. ".png")
    ring:align(lvgl.ALIGN.CENTER, 0, 0)

    -- Widget Inner Elements (Icon, Value, Label)
    local w_icon = lvgl.Image(widget_cont)
    w_icon:align(lvgl.ALIGN.TOP_MID, 0, 16)

    local w_val = lvgl.Image(widget_cont)
    w_val:align(lvgl.ALIGN.CENTER, 0, 2)

    local w_lbl = lvgl.Image(widget_cont)
    w_lbl:align(lvgl.ALIGN.BOTTOM_MID, 0, -14)

    -- Set static icon & label sprite based on widget_type
    w_icon:set_src("assets/icon_" .. widget_type .. "_" .. theme_color .. ".png")
    w_lbl:set_src("assets/label_" .. widget_type .. ".png")

    -- Update Timer
    local function update_time()
        local hour = get_dataman_value("time.hour", 12)
        local min = get_dataman_value("time.minute", 15)

        local h_tens = math.floor(hour / 10)
        local h_units = hour % 10
        local m_tens = math.floor(min / 10)
        local m_units = min % 10

        h1:set_src(string.format("raw/digits/%d.png", h_tens))
        h2:set_src(string.format("raw/digits/%d.png", h_units))
        m1:set_src(string.format("raw/digits/%d.png", m_tens))
        m2:set_src(string.format("raw/digits/%d.png", m_units))
    end

    local function update_widget()
        local val_str = "0"
        if widget_type == "heart_rate" then
            local hr = get_dataman_value("heart_rate.current", 78)
            val_str = tostring(hr)
        elseif widget_type == "sleep" then
            -- Sleep in minutes converted to hours with one decimal place
            local sleep_mins = get_dataman_value("sleep.total_minutes", 474)
            local hrs = sleep_mins / 60.0
            val_str = string.format("%.1f", hrs)
        elseif widget_type == "steps" then
            local st = get_dataman_value("steps.current", 8420)
            val_str = tostring(st)
        elseif widget_type == "battery" then
            local bat = get_dataman_value("battery.level", 85)
            val_str = tostring(bat)
        end
        -- Load composite number sprite generated during build
        w_val:set_src("assets/num_" .. val_str .. "_" .. theme_color .. ".png")
    end

    update_time()
    update_widget()

    local timer = lvgl.Timer(function()
        update_time()
        update_widget()
    end, 1000)
end

return core
