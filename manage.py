import os
import logging
import unittest
from flask_cors import CORS

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')


from apscheduler.schedulers.background import BackgroundScheduler

from dotenv import load_dotenv

dotenv_path=os.path.join(os.path.dirname(__file__),'.env') # chemin des variables d'environnement, on peut remplace .env par un autre repertoire sur le serveur
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path)


from app.main import  create_app, db,Base, define_mail_infos, verifier_et_cloturer_interim


app = create_app('default')


CORS(app)


from app.main.controllers.GenericController import routeg
from app.main.controllers.AuthentificationController import routeauth
from app.main.controllers.GedController import routeged
from app.main.controllers.GecController import routegec
from app.main.controllers.GebController import routegeb
from app.main.controllers.GefController import routegef
#enregistrement des controlleurs
app.register_blueprint(routegef)
app.register_blueprint(routegeb)
app.register_blueprint(routeged)
app.register_blueprint(routegec)
app.register_blueprint(routeg)
app.register_blueprint(routeauth)





app.app_context().push()
define_mail_infos(app)# recupération des infos SMPT depuis la base de donnée





Base.prepare(db.engine,reflect=True)

# Tâche planifiée
scheduler = BackgroundScheduler(timezone="UTC")
scheduler.add_job(func=lambda: verifier_et_cloturer_interim(app), trigger="cron", hour=0, minute=5)
#scheduler.add_job(func=lambda: verifier_et_cloturer_interim(app), trigger="interval", seconds=50)
scheduler.start()
logging.info(f"[scheduler] Démarré. Prochain déclenchement: {scheduler.get_jobs()[0].next_run_time}")








