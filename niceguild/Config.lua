local addonName, ns = ...

ns.MESSAGE_TAB_COUNT = 50
ns.MESSAGE_SECTIONS = {
    { kind = "level", label = "Congrats", enabled = "enableCongrats", pool = "congratsTabs" },
    { kind = "welcome", label = "Welcome", enabled = "enableWelcome", pool = "welcomeTabs" },
    { kind = "ding", label = "Ding", enabled = "enableDing", pool = "dingTabs" },
}

function ns.GetMessageTabs(kind)
    for _, section in ipairs(ns.MESSAGE_SECTIONS) do
        if section.kind == kind then return ns.db and ns.db[section.pool] end
    end
end

-- Default message templates and configuration schema
local function HasUsableText(text)
    return type(text) == "string" and text:match("%S") ~= nil
end

local function NormalizeTabs(tabs, legacyText, legacyEnabled, defaultText)
    if type(tabs) ~= "table" then
        tabs = {}
    end

    local useLegacyText = type(legacyText) == "string"
        and (type(tabs[1]) ~= "table" or type(tabs[1].text) ~= "string")

    for i = 1, ns.MESSAGE_TAB_COUNT do
        local tab = tabs[i]
        if type(tab) ~= "table" then
            tab = {}
            tabs[i] = tab
        end

        if type(tab.enabled) ~= "boolean" then
            tab.enabled = false
        end

        if type(tab.text) ~= "string" then
            tab.text = (i == 1) and defaultText or ""
        end
    end

    if useLegacyText then
        tabs[1].text = legacyText
        tabs[1].enabled = legacyEnabled == true and HasUsableText(legacyText)
    end

    return tabs
end

function ns.InitializeSavedVariables()
    if type(NiceGuildDB) ~= "table" then
        NiceGuildDB = {}
    end

    if type(NiceGuildDB.enableCongrats) ~= "boolean" then NiceGuildDB.enableCongrats = false end
    if type(NiceGuildDB.enableWelcome) ~= "boolean" then NiceGuildDB.enableWelcome = false end
    if type(NiceGuildDB.enableDing) ~= "boolean" then NiceGuildDB.enableDing = false end
    -- Obsolete on WoW: Forever (no realm suffix). Drop it from existing SavedVariables.
    NiceGuildDB.useShortName = nil
    if type(NiceGuildDB.selfNameCache) ~= "table" then NiceGuildDB.selfNameCache = {} end

    NiceGuildDB.congratsTabs = NormalizeTabs(
        NiceGuildDB.congratsTabs,
        NiceGuildDB.congratsText,
        NiceGuildDB.enableCongrats,
        "{star} Grats {{name}}! {star}"
    )
    NiceGuildDB.welcomeTabs = NormalizeTabs(
        NiceGuildDB.welcomeTabs,
        NiceGuildDB.welcomeText,
        NiceGuildDB.enableWelcome,
        "{triangle} Welcome to the guild, {{name}}!"
    )
    NiceGuildDB.congratsText = nil
    NiceGuildDB.welcomeText = nil
    NiceGuildDB.dingTabs = NormalizeTabs(NiceGuildDB.dingTabs, nil, false, "{star} Ding! I just hit level {{newLevel}}!")

    ns.db = NiceGuildDB
end

-- Uniform 1/N random selection from enabled, non-whitespace tabs within 255 char limit
function ns.PickRandomEnabledTab(kind, memberName, memberClass, memberLevel)
    if not ns.db then return nil end
    local tabs = ns.GetMessageTabs(kind)
    if not tabs then return nil end

    local eligible = {}
    for i = 1, ns.MESSAGE_TAB_COUNT do
        local tab = tabs[i]
        if tab and tab.enabled and tab.text then
            local trimmed = tab.text:gsub("^%s+", ""):gsub("%s+$", "")
            if trimmed ~= "" then
                local sampleName = memberName or "Adventurer"
                local sampleFormatted = ns.FormatTemplate(trimmed, sampleName, memberClass, memberLevel, kind)
                if sampleFormatted and HasUsableText(sampleFormatted) and string.len(sampleFormatted) <= 255 then
                    table.insert(eligible, trimmed)
                end
            end
        end
    end

    if #eligible == 0 then
        return nil
    end

    local idx = math.random(1, #eligible)
    return eligible[idx]
end
