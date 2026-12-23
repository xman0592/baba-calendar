# -*- coding: utf-8 -*-
"""提醒链路冒烟测试：到点任务会触发提醒并标记 notified"""
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8765/index.html"

def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width":390,"height":844}, locale="zh-CN", timezone_id="Asia/Shanghai")
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(BASE)
        page.wait_for_timeout(400)
        # 造一条 1 分钟前到点、开了提醒的任务
        page.evaluate("""() => {
          const now = new Date();
          const d = now.getFullYear()+'-'+String(now.getMonth()+1).padStart(2,'0')+'-'+String(now.getDate()).padStart(2,'0');
          const t = String(now.getHours()).padStart(2,'0')+':'+String(now.getMinutes()).padStart(2,'0');
          const raw = JSON.parse(localStorage.getItem('baba-calendar-v1') || '{"tasks":[]}');
          raw.tasks.push({id:'rem1',title:'测试到点提醒',date:d,time:t,quadrant:2,note:'',remind:true,remindBefore:0,done:false,notified:false,createdAt:Date.now()});
          localStorage.setItem('baba-calendar-v1', JSON.stringify(raw));
        }""")
        page.reload()
        page.wait_for_timeout(800)
        toast = page.locator("#toast").text_content()
        assert "测试到点提醒" in toast, "toast=" + toast
        notified = page.evaluate("() => JSON.parse(localStorage.getItem('baba-calendar-v1')).tasks.find(t=>t.id==='rem1').notified")
        assert notified is True, notified
        # 已完成的任务不提醒
        page.evaluate("""() => {
          const raw = JSON.parse(localStorage.getItem('baba-calendar-v1'));
          raw.tasks.push({id:'rem2',title:'已完成的',date:raw.tasks[0].date,time:raw.tasks[0].time,quadrant:1,note:'',remind:true,remindBefore:0,done:true,notified:false,createdAt:Date.now()});
          localStorage.setItem('baba-calendar-v1', JSON.stringify(raw));
        }""")
        page.reload()
        page.wait_for_timeout(500)
        assert page.locator("#toast").text_content() == "", page.locator("#toast").text_content()
        assert not errs, errs
        print("REMIND TEST PASSED")
        b.close()

if __name__ == "__main__":
    main()
