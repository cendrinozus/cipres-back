from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_alchemydumps import AlchemyDumps
from flask_bcrypt import Bcrypt
from flask_marshmallow import Marshmallow
from sqlalchemy.orm import relationship, backref
from sqlalchemy import  Table,Column,PrimaryKeyConstraint,ForeignKey
from sqlalchemy.ext.automap import automap_base






from .config import config


db = SQLAlchemy()
ma = Marshmallow()
Base=automap_base()
#Pour la sauvegarde de la base de données
alchemydumps = AlchemyDumps()

flask_bcrypt = Bcrypt()

black_listed_params=["package","classe","userId","lastRecords","start","limit","ids","callback","page","_dc","controller","format","action","node","debut","vue"]


def create_app(config_name):
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    db.init_app(app)
    ma.init_app(app)
    alchemydumps.init_app(app,db)
    flask_bcrypt.init_app(app)
    
    return app

