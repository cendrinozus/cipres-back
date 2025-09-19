from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_marshmallow import Marshmallow
""" import warnings
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from flask_marshmallow import Marshmallow """
from sqlalchemy.orm import relationship, backref
from sqlalchemy import  Table,Column,PrimaryKeyConstraint,ForeignKey
from sqlalchemy.ext.automap import automap_base







from .config import config


db = SQLAlchemy()
ma = Marshmallow()
Base=automap_base()


flask_bcrypt = Bcrypt()
# cette liste contient les variables urls spécifiques qui doivent etre traitées séparément dans les génériques
black_listed_params=["leStatut","entite_id","budget_id","typeCourrierArrivee_id","lesConcernes","typeCourrierDepart_id","sousTypeCourrierArrivee_id","sousTypeCourrierDepart_id","estCloture"\
                     ,"typeDocument_id","package","classe","userId","lastRecords","start","limit","ids","callback"\
                    ,"page","_dc","controller","format","action","node","debut","vue","sousTypeDocument_id","parcoursEnProfondeur","query",\
                    "sortField","filters","sortOrder","multiSortMeta","rows","first","pageCount"]


def create_app(config_name):
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    db.init_app(app)
    ma.init_app(app)
   
    flask_bcrypt.init_app(app)
    
    return app
    

def define_mail_infos(app): #ajoute des parametre SMPT aux variables de configuration de l'application
    donnee=db.session.execute("SELECT * FROM generic_parametre WHERE code='P6'").fetchone()
    infos_mail=donnee.valeur.split(',')
    if (len(infos_mail)==6):
        app.config["MAIL_SERVER"] = infos_mail[0]
        app.config["MAIL_PORT"] = int(infos_mail[1])
        app.config["MAIL_USERNAME"] = infos_mail[2]
        app.config["MAIL_DEFAULT_SENDER"] = infos_mail[2]
        app.config["MAIL_PASSWORD"] = infos_mail[3]
        app.config["MAIL_USE_TLS"] = True
        app.config["MAIL_USE_SSL"] = False
    

