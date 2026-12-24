# -*- coding: utf-8 -*-
"""爸爸行事历 冒烟测试：Playwright 手机视口跑一遍核心流程"""
import os, sys, json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8765/index.html"
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_shots")
os.makedirs(SHOTS, exist_ok=True)

errors = []

def shot(page, name):
    page.screenshot(path=os.path.join(SHOTS, name + ".png"))

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  locale="zh-CN", timezone_id="Asia/Shanghai")
        page = ctx.new_page()
        page.on("console", lambda m: errors.append("console." + m.type + ": " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

        page.goto(BASE)
        page.wait_for_timeout(500)
        shot(page, "01_home")
        import datetime
        TOM = (datetime.date.today() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")

        # 1. 新增：今天 14:30 重要不紧急 带提醒
        page.click("#btnAdd")
        page.wait_for_timeout(350)
        page.fill("#fTitle", "和客户确认胶水报价")
        page.fill("#fTime", "14:30")
        page.click('#quadPick button[data-q="2"]')
        page.fill("#fNote", "带样品和上次的报价单")
        page.check("#fRemind")
        shot(page, "02_add_sheet")
        page.click("#btnSave")
        page.wait_for_timeout(300)

        # 2. 新增：今天 重要且紧急
        page.click("#btnAdd")
        page.wait_for_timeout(300)
        page.fill("#fTitle", "回复银行续贷资料")
        page.click('#quadPick button[data-q="1"]')
        page.click("#btnSave")
        page.wait_for_timeout(300)

        # 3. 新增：明天 紧急不重要
        page.click("#btnAdd")
        page.wait_for_timeout(300)
        page.fill("#fTitle", "取快递")
        page.fill("#fDate", TOM)
        page.click('#quadPick button[data-q="3"]')
        page.click("#btnSave")
        page.wait_for_timeout(300)
        shot(page, "03_home_with_tasks")

        # 检查今日清单
        titles = page.eval_on_selector_all("#dayList .task .task-title", "els => els.map(e => e.textContent)")
        assert titles == ["和客户确认胶水报价", "回复银行续贷资料"], titles
        # 日历格子有今日选中
        assert page.locator(".cal-day.sel").count() == 1

        # 4. 勾选完成（完成后沉到列表底部）
        page.click('#dayList .task:has-text("和客户确认胶水报价") .chk')
        page.wait_for_timeout(200)
        assert page.locator("#dayList .task.done").count() == 1
        assert page.locator('#dayList .task.done .task-title').text_content() == "和客户确认胶水报价"
        page.click('#dayList .task.done .chk')  # 取消完成
        page.wait_for_timeout(200)
        assert page.locator("#dayList .task.done").count() == 0

        # 5. 选明天看任务
        page.click(f'.cal-day[data-date="{TOM}"]')
        page.wait_for_timeout(200)
        titles = page.eval_on_selector_all("#dayList .task .task-title", "els => els.map(e => e.textContent)")
        assert titles == ["取快递"], titles
        shot(page, "04_tomorrow")

        # 6. 四象限视图
        page.click('.nav-item[data-view="quadrant"]')
        page.wait_for_timeout(300)
        assert page.locator("#mnum1").text_content() == "1"
        assert page.locator("#mnum2").text_content() == "1"
        assert page.locator("#mnum3").text_content() == "1"
        assert page.locator("#mnum4").text_content() == "0"
        shot(page, "05_quadrant")

        # 7. 编辑：把「取快递」改成第4象限
        page.click('#qsec3 .task .task-main')
        page.wait_for_timeout(350)
        shot(page, "06_edit_sheet")
        page.click('#quadPick button[data-q="4"]')
        page.click("#btnSave")
        page.wait_for_timeout(300)
        assert page.locator("#mnum3").text_content() == "0"
        assert page.locator("#mnum4").text_content() == "1"

        # 8. 导出一个 .ics
        page.click('#qsec4 .task .task-main')
        page.wait_for_timeout(300)
        with page.expect_download() as dl:
            page.click("#btnIcs")
        d = dl.value
        ics_path = os.path.join(SHOTS, "export.ics")
        d.save_as(ics_path)
        ics = open(ics_path, encoding="utf-8").read()
        assert "BEGIN:VEVENT" in ics and "取快递" in ics and "VALARM" in ics, ics
        assert d.suggested_filename.endswith(".ics"), d.suggested_filename
        page.click("#mask", position={"x": 10, "y": 10})
        page.wait_for_timeout(300)
        assert not page.locator("#taskSheet").evaluate("el => el.classList.contains('show')")

        # 9. 刷新后数据还在
        page.reload()
        page.wait_for_timeout(500)
        page.click('.nav-item[data-view="quadrant"]')
        page.wait_for_timeout(200)
        assert page.locator("#mnum1").text_content() == "1"
        assert page.locator("#mnum4").text_content() == "1"

        # 10. 设置面板 + 导出备份
        page.click("#btnSettings")
        page.wait_for_timeout(300)
        shot(page, "07_settings")
        with page.expect_download() as dl2:
            page.click("#btnExport")
        b_path = os.path.join(SHOTS, "backup.json")
        dl2.value.save_as(b_path)
        bk = json.loads(open(b_path, encoding="utf-8").read())
        assert len(bk["tasks"]) == 3, len(bk["tasks"])
        page.click("#mask", position={"x": 10, "y": 10})

        # 11. 过期提醒条：造一条昨天的任务
        page.evaluate("""() => {
            const d = new Date(); d.setDate(d.getDate()-1);
            const ds = d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
            const raw = JSON.parse(localStorage.getItem('baba-calendar-v1'));
            raw.tasks.push({id:'old1',title:'上周没回的电话',date:ds,time:'',quadrant:2,note:'',remind:false,remindBefore:0,done:false,notified:false,createdAt:Date.now()});
            localStorage.setItem('baba-calendar-v1', JSON.stringify(raw));
        }""")
        page.reload()
        page.wait_for_timeout(500)
        assert page.locator("#overdueBar .overdue-item").count() == 1
        shot(page, "08_overdue")
        page.click('#overdueBar [data-act="move"]')
        page.wait_for_timeout(300)
        assert page.locator("#overdueBar .overdue-item").count() == 0
        titles = page.eval_on_selector_all("#dayList .task .task-title", "els => els.map(e => e.textContent)")
        assert "上周没回的电话" in titles, titles

        # 12. 桌面宽屏看一眼
        page.set_viewport_size({"width": 900, "height": 800})
        page.wait_for_timeout(200)
        page.click('.nav-item[data-view="calendar"]')
        page.wait_for_timeout(200)
        shot(page, "09_desktop")

        browser.close()

    if errors:
        print("FAIL: JS errors:")
        for e in errors:
            print("  ", e)
        sys.exit(1)
    print("ALL TESTS PASSED")

if __name__ == "__main__":
    main()
