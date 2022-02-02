import os
import unittest
from flask_cors import CORS


from app.main import  create_app, db,Base


app = create_app('default')

CORS(app)





from app.main.controllers.GenericController import routeg
from app.main.controllers.AuthentificationController import routeauth
from app.main.controllers.GedController import routeged


app.register_blueprint(routeg)
app.register_blueprint(routeauth)
app.register_blueprint(routeged)

app.app_context().push()


Base.prepare(db.engine,reflect=True)
"bbbb"
"bbbb"
"bbbb111"





