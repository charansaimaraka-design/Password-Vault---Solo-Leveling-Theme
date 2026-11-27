"""Optional desktop window and tray. Closing the window exits the vault."""
import threading, webbrowser
from server import start, HOST
import webview
import pystray
from PIL import Image, ImageDraw
from game_server import start_game
game_server=start_game(); server=start(); threading.Thread(target=server.serve_forever,daemon=True).start()
window=webview.create_window('System Vault','http://'+HOST,width=1400,height=900)
img=Image.new('RGB',(64,64),'#071226'); d=ImageDraw.Draw(img); d.polygon([(32,5),(56,20),(50,49),(32,60),(14,49),(8,20)],outline='#38c8ff',width=4); d.rectangle((23,27,41,44),fill='#38c8ff')
def quit_app(icon,item):
 icon.stop(); window.destroy()
tray=pystray.Icon('vault',img,'System Vault',pystray.Menu(pystray.MenuItem('Show vault',lambda i,m:window.show()),pystray.MenuItem('Hide window',lambda i,m:window.hide()),pystray.MenuItem('Open browser',lambda i,m:webbrowser.open('http://'+HOST)),pystray.MenuItem('Exit',quit_app)))
tray.run_detached()
try: webview.start()
finally: tray.stop(); server.shutdown(); game_server.shutdown()
