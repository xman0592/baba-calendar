# -*- coding: utf-8 -*-
"""v2 提醒增强测试：多提醒点 / 稍后提醒 / 重复任务 / 每天早报 / 安卓本地闹钟桥（mock）"""
import datetime
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8765/index.html"
TODAY = datetime.date.today().strftime("%Y-%m-%d")
TOM = (datetime.date.today() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")

NATIVE_MOCK = """
window.__alarms = [];
window.BabaAlarm = {
  schedule: function(id, title, body, at){ window.__alarms.push({id:id, title:title, body:body, at:at}); },
  cancelAll: function(){ window.__alarms = []; },
  hasNotificationPermission: function(){ return true; },
  requestNotificationPermission: function(){}
};
"""

def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width":390,"height":844}, locale="zh-CN", timezone_id="Asia/Shanghai")
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(BASE)
        page.wait_for_timeout(400)

        # 1. 多提醒点 UI：勾选提醒后 chips 可用，可多选
        page.click("#btnAdd"); page.wait_for_timeout(300)
        page.fill("#fTitle", "多提醒任务")
        page.fill("#fTime", "15:00")
        chips_off = page.locator("#remindChips").evaluate("el => el.classList.contains('off')")
        assert chips_off, "未勾提醒前 chips 应置灰"
        page.check("#fRemind")
        assert not page.locator("#remindChips").evaluate("el => el.classList.contains('off')")
        # 默认 [10, 0]；再加 提前1天 + 提前1小时，去掉 提前10分
        page.click('#remindChips button[data-m="1440"]')
        page.click('#remindChips button[data-m="60"]')
        page.click('#remindChips button[data-m="10"]')
        page.select_option("#fRepeat", "daily")
        page.click("#btnSave"); page.wait_for_timeout(400)
        t = page.evaluate("() => JSON.parse(localStorage.getItem('baba-calendar-v1')).tasks.find(t=>t.title==='多提醒任务')")
        assert t["remindMins"] == [0, 60, 1440], t
        assert t["repeat"] == "daily", t
        assert t["remindBefore"] == 0, t

        # 2. 重复任务：勾完成 → 自动生成明天那一条
        page.click('#dayList .task:has-text("多提醒任务") .chk')
        page.wait_for_timeout(300)
        tasks = page.evaluate("() => JSON.parse(localStorage.getItem('baba-calendar-v1')).tasks")
        today_done = [x for x in tasks if x["title"] == "多提醒任务" and x["date"] == TODAY]
        tmp_open = [x for x in tasks if x["title"] == "多提醒任务" and x["date"] == TOM]
        assert len(today_done) == 1 and today_done[0]["done"] is True, today_done
        assert len(tmp_open) == 1 and tmp_open[0]["done"] is False and tmp_open[0]["repeat"] == "daily", tmp_open
        assert tmp_open[0]["remindMins"] == [0, 60, 1440], tmp_open[0]

        # 3. 多提醒点触发：时间=现在-1分，提前10分&准时都已到点 → 两个 fired key，弹提醒条可稍后提醒
        page.evaluate("""() => {
          const d = new Date(); d.setMinutes(d.getMinutes() - 1);
          const ds = d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
          const tm = String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0');
          const raw = JSON.parse(localStorage.getItem('baba-calendar-v1') || '{"tasks":[]}');
          raw.tasks.push({id:'mrem',title:'多点多触发',date:ds,time:tm,quadrant:1,note:'',remind:true,remindMins:[10,0],done:false,createdAt:Date.now()});
          localStorage.setItem('baba-calendar-v1', JSON.stringify(raw));
        }""")
        page.reload(); page.wait_for_timeout(700)
        m = page.evaluate("() => JSON.parse(localStorage.getItem('baba-calendar-v1')).tasks.find(t=>t.id==='mrem')")
        assert m["fired"].get("10") is True and m["fired"].get("0") is True, m["fired"]
        assert m["notified"] is True, m
        assert "多点多触发" in page.locator("#toast").text_content()
        assert page.locator("#snoozeBar").evaluate("el => el.classList.contains('show')")
        # 稍后 10 分钟
        page.click('#snoozeBar [data-act="snooze"]'); page.wait_for_timeout(300)
        m = page.evaluate("() => JSON.parse(localStorage.getItem('baba-calendar-v1')).tasks.find(t=>t.id==='mrem')")
        assert m["snoozeAt"] > 0, m
        # 把 snoozeAt 拨到过去 → 重新触发一次并清掉
        page.evaluate("""() => {
          const raw = JSON.parse(localStorage.getItem('baba-calendar-v1'));
          raw.tasks.find(t=>t.id==='mrem').snoozeAt = Date.now() - 1000;
          localStorage.setItem('baba-calendar-v1', JSON.stringify(raw));
        }""")
        page.reload(); page.wait_for_timeout(700)
        m = page.evaluate("() => JSON.parse(localStorage.getItem('baba-calendar-v1')).tasks.find(t=>t.id==='mrem')")
        assert m["snoozeAt"] == 0, m

        # 4. 每天早报：设 00:00 并开启 → 触发一次，记 lastBriefDate
        page.evaluate("""() => {
          const raw = JSON.parse(localStorage.getItem('baba-calendar-v1'));
          raw.settings = {dailyBrief:true, dailyBriefTime:'00:00', lastBriefDate:''};
          localStorage.setItem('baba-calendar-v1', JSON.stringify(raw));
        }""")
        page.reload(); page.wait_for_timeout(700)
        st = page.evaluate("() => JSON.parse(localStorage.getItem('baba-calendar-v1')).settings")
        assert st["lastBriefDate"] == TODAY, st
        st2 = page.evaluate("() => { const s = JSON.parse(localStorage.getItem('baba-calendar-v1')).settings; return s.lastBriefDate; }")
        assert st2 == TODAY
        # 设置面板回显
        page.click("#btnSettings"); page.wait_for_timeout(300)
        assert page.is_checked("#setBriefOn")
        assert page.input_value("#setBriefTime") == "00:00"
        page.click("#mask", position={"x":10,"y":10}); page.wait_for_timeout(200)

        # 5. 多提醒 + 重复 导出 ics：多个 VALARM + RRULE
        page.click("#btnAdd"); page.wait_for_timeout(300)
        page.fill("#fTitle", "导出测试")
        page.fill("#fTime", "09:00")
        page.check("#fRemind")
        page.select_option("#fRepeat", "weekly")
        page.click("#btnSave"); page.wait_for_timeout(400)
        page.click('#dayList .task:has-text("导出测试") .task-main'); page.wait_for_timeout(300)
        with page.expect_download() as dl:
            page.click("#btnIcs")
        ics_path = r"C:\Windows\system32\ccbots\baba-calendar\_export_v2.ics"
        dl.value.save_as(ics_path)
        ics = open(ics_path, encoding="utf-8").read()
        assert ics.count("BEGIN:VALARM") == 2 and "RRULE:FREQ=WEEKLY" in ics, ics
        page.click("#mask", position={"x":10,"y":10}); page.wait_for_timeout(200)

        # 6. 安卓本地闹钟桥（mock window.BabaAlarm）
        ctx2 = b.new_context(viewport={"width":390,"height":844}, locale="zh-CN", timezone_id="Asia/Shanghai")
        ctx2.add_init_script(NATIVE_MOCK)
        pg = ctx2.new_page()
        pg.on("pageerror", lambda e: errs.append("native:" + str(e)))
        pg.goto(BASE); pg.wait_for_timeout(400)
        pg.click("#btnAdd"); pg.wait_for_timeout(300)
        pg.fill("#fTitle", "吃药")
        pg.fill("#fTime", "20:00")
        pg.check("#fRemind")
        pg.click('#remindChips button[data-m="60"]')  # 默认[10,0] + 60 → [0,10,60]
        pg.select_option("#fRepeat", "daily")
        pg.click("#btnSave"); pg.wait_for_timeout(900)
        alarms = pg.evaluate("() => window.__alarms")
        mine = [a for a in alarms if "吃药" in a["title"]]
        assert len(mine) >= 2 * 20, ("重复任务应排未来多天闹钟", len(mine))
        # 校验时间点：某一条 = 当天 20:00 前 60 分钟
        base = [a for a in mine if a["title"] == "⏰ 吃药"]
        assert any(t0 % 60000 == 0 for t0 in [a["at"] for a in base]), base[:3]
        # 任务提醒在 APP 内不重复弹网页通知
        pg.evaluate("""() => {
          const raw = JSON.parse(localStorage.getItem('baba-calendar-v1'));
          const d = new Date(); d.setMinutes(d.getMinutes() - 1);
          const ds = d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
          const tm = String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0');
          raw.tasks.push({id:'past1',title:'网页不该弹',date:ds,time:tm,quadrant:1,note:'',remind:true,remindMins:[0],done:false,notified:false,createdAt:Date.now()});
          localStorage.setItem('baba-calendar-v1', JSON.stringify(raw));
        }""")
        pg.reload(); pg.wait_for_timeout(700)
        assert "网页不该弹" not in pg.locator("#toast").text_content()
        # 测试提醒按钮 → 6 秒后本地闹钟
        pg.click("#btnSettings"); pg.wait_for_timeout(300)
        assert "APP" in pg.locator("#notifyStatus").text_content()
        pg.click("#btnTestNotify"); pg.wait_for_timeout(500)
        alarms = pg.evaluate("() => window.__alarms")
        assert any(a["id"] == 1999999999 for a in alarms), "测试提醒应排进本地闹钟"
        # 开启每天早报 → 未来 7 天早报排进本地闹钟
        pg.check("#setBriefOn"); pg.wait_for_timeout(900)
        alarms = pg.evaluate("() => window.__alarms")
        briefs = [a for a in alarms if a["title"].startswith("☀️ 今日清单")]
        assert len(briefs) >= 5, len(briefs)

        if errs:
            print("ERRORS:", errs)
        assert not errs, errs
        print("V2 REMIND TESTS PASSED")
        b.close()

if __name__ == "__main__":
    main()
