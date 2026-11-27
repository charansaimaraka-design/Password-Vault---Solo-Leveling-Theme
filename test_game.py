"""Optional browser smoke test: pip install playwright; install Chromium or set CHROMIUM."""
import os, threading, urllib.request, urllib.error
from game_server import start_game, HOST
from playwright.sync_api import sync_playwright
server=start_game(); url='http://'+HOST
try:
 for path in ['/api/state','/vault.enc','/../server.py']:
  try: urllib.request.urlopen(url+path); raise AssertionError(path)
  except urllib.error.HTTPError as e: assert e.code==404
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox']); page=browser.new_page(); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(url);page.select_option('#class','Knight');page.click('#enter');page.wait_for_timeout(250);assert 'Wave 1' in page.locator('#hud').inner_text()
  page.keyboard.down('d');page.wait_for_timeout(300);page.keyboard.up('d');page.click('#save');state=page.evaluate("JSON.parse(localStorage.getItem('shadow-dungeon-v1'))");assert state['run']['hero']['x']>400 and state['class']=='Knight'
  page.reload();assert 'Wave 1' in page.locator('#hud').inner_text();page.click('#pause');page.wait_for_timeout(100)
  # Exercise game mechanics with controlled state, avoiding a lengthy playthrough.
  page.evaluate("""() => {let e=run.enemies[0];e.x=run.hero.x+10;e.y=run.hero.y;e.hp=1;run.hero.cd=0;attack();extract();summon();save();renderUI();}""");state=page.evaluate("JSON.parse(localStorage.getItem('shadow-dungeon-v1'))");assert state['kills']==1 and state['shadows']==1 and len(state['run']['allies'])==1
  page.evaluate("""() => {p.gold=100;p.points=2;p.quest.kills=15;renderUI();}""");page.click('#buy');page.locator('#skills button').first.click();page.click('#claim');page.evaluate('finish(true)');state=page.evaluate("JSON.parse(localStorage.getItem('shadow-dungeon-v1'))");assert state['rank']==1 and state['clears']==1 and state['quest']['claimed'] and state['gear'] and state['skills']['Power']==1
  page.click('#endless');assert page.evaluate('run.endless');assert not errors,errors;browser.close()
 print('PASS: isolated static routes, browser load, movement, save/resume, combat, extraction, summon, shop, skills, quest, rank and endless entry')
finally: server.shutdown();server.server_close()
