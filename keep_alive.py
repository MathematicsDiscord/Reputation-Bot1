from flask import Flask
from threading import Thread

app = Flask(__name__)

@app.route("/")
def home():
    return "Server is running. \n Bot is alive and operational."

def run():
    app.run(host="0.0.0.0", port=8080)

def keep_alive():
    Thread(target=run, daemon=True).start()
    
"""I constantly use this either for the bot to be online and get the uptime status emailed to me
i dont know if yall are interested in doing stuff with but im commting this anyways
"""
