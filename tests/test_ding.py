import unittest

from lua_test_harness import load_addon_file, make_runtime


class DingTests(unittest.TestCase):
    def setUp(self):
        self.lua = make_runtime(with_ui=True)
        self.ns = self.lua.table()
        self.lua.execute('''
            SlashCmdList = {}; sent = {}; requests = 0; now = 100
            function IsInGuild() return true end
            function GetTime() return now end
            function GetMaxPlayerLevel() return 60 end
            function UnitNameUnmodified() return "Windfury", "Wim" end
            function UnitClass() return "Mage" end
            function UnitLevel() return 41 end
            C_ChatInfo = {
                SendChatMessage = function(text, channel) sent[#sent+1] = {text, channel} end,
                RegisterAddonMessagePrefix = function(prefix) registeredPrefix = prefix end,
                SendAddonMessage = function(prefix, text, channel) sent[#sent+1] = {text, channel, prefix} end,
            }
            C_GuildInfo = { GuildRoster = function() requests = requests + 1 end }
        ''')
        for name in ('Init', 'Config', 'Tokens', 'Events', 'Slash', 'UI_Widgets', 'UI_Tabs', 'UI_Main'):
            load_addon_file(self.lua, name + '.lua', self.ns)
        self.ns.InitializeSavedVariables()

    def fire(self, event, *args):
        frames = self.lua.globals().CREATED_FRAMES
        for i in range(1, len(frames) + 1):
            frame = frames[i]
            if frame.events and frame.events[event] and frame.scripts.OnEvent:
                frame.scripts.OnEvent(frame, event, *args)

    def test_live_ding_expands_case_variants_and_sends_refresh_after_chat(self):
        self.ns.db.enableDing = True
        self.lua.globals().NiceGuildDB.dingTabs = self.lua.eval('''{{enabled=true, text="{{playerName}}|{{playername}}|{{PLAYERNAME}}|{{playerClass}}|{{playerclass}}|{{PLAYERCLASS}}|{{newLevel}}|{{levelsToCap}}"}}''')
        self.ns.InitializeSavedVariables()
        self.fire('PLAYER_LOGIN')
        self.fire('PLAYER_LEVEL_UP', 42)
        sent = self.lua.globals().sent
        self.assertEqual(len(sent), 2)
        self.assertEqual(sent[1][1], 'Windfury Wim|windfury wim|WINDFURY WIM|Mage|mage|MAGE|42|18')
        self.assertEqual(sent[1][2], 'GUILD')
        self.assertEqual(sent[2][2], 'GUILD')
        self.assertEqual(sent[2][3], self.lua.globals().registeredPrefix)

    def test_hint_only_requests_roster_and_is_throttled(self):
        g = self.lua.globals()
        self.fire('PLAYER_LOGIN')
        g.now = 160
        self.fire('CHAT_MSG_ADDON', 'NiceGuild', 'ding:1', 'PARTY', 'Alice Amber')
        self.assertEqual(g.requests, 1)
        self.fire('CHAT_MSG_ADDON', 'NiceGuild', 'ding:1', 'GUILD', 'Alice Amber')
        self.fire('CHAT_MSG_ADDON', 'NiceGuild', 'ding:1', 'GUILD', 'Alice Amber')
        self.assertEqual(g.requests, 2)
        self.assertEqual(len(g.sent), 0)

    def test_disabled_or_blocked_ding_sends_no_refresh_hint(self):
        g = self.lua.globals()
        self.ns.db.dingTabs[1].enabled = True
        self.fire('PLAYER_LEVEL_UP', 42)
        self.assertEqual(len(g.sent), 0)
        self.ns.db.enableDing = True
        self.lua.execute('function C_ChatInfo.InChatMessagingLockdown() return true end')
        self.fire('PLAYER_LEVEL_UP', 43)
        self.assertEqual(len(g.sent), 0)

    def test_ding_picker_inserts_into_its_own_slot_and_previews_cap(self):
        g = self.lua.globals()
        self.ns.ShowConfig()
        frame = g.FindFrameByName('NiceGuildConfigFrame')
        frame.sectionTabs.ding.scripts.OnClick()
        ding = frame.sections.ding
        ding.tabs[50].scripts.OnClick()
        buttons = ding.tokenButtons
        self.assertIsNone(buttons['{{zone}}'])
        self.assertIsNone(frame.sections.level.tokenButtons['{{newLevel}}'])
        self.assertIsNotNone(frame.sections.level.tokenButtons['{{levelsToCap}}'])
        self.assertIsNotNone(frame.sections.welcome.tokenButtons['{{levelsToCap}}'])
        buttons['{{levelsToCap}}'].scripts.OnClick()
        self.assertEqual(self.ns.db.dingTabs[50].text, '{{levelsToCap}}')
        self.assertEqual(ding.previewText.text, '19')
        g.UnitLevel = self.lua.eval('function() return 60 end')
        self.ns.RefreshConfigUI()
        self.assertEqual(ding.previewText.text, '0')

    def test_all_sections_have_fifty_slots(self):
        self.assertEqual(len(self.ns.db.congratsTabs), 50)
        self.assertEqual(len(self.ns.db.welcomeTabs), 50)
        self.assertEqual(len(self.ns.db.dingTabs), 50)
        self.assertFalse(self.ns.db.enableDing)
