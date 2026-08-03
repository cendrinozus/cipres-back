import logging
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from sqlalchemy import text
from flask_marshmallow import Marshmallow
import   copy
""" import warnings
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from flask_marshmallow import Marshmallow """
from sqlalchemy.orm import relationship, backref
from sqlalchemy import  Table,Column,PrimaryKeyConstraint,ForeignKey
from sqlalchemy.ext.automap import automap_base

from sqlalchemy.dialects.mysql import dialect
from sqlalchemy.dialects.mysql import DOUBLE
from sqlalchemy import Float
from datetime import datetime
dialect.ischema_names['double'] = Float







from .config import config


db = SQLAlchemy()
ma = Marshmallow()
Base=automap_base()


from app.main.models.generic.interim import Interim
from app.main.models.generic.utilisateur import Utilisateur
from app.main.models.generic.fonction import Fonction
from app.main.models.generic.groupe import Groupe
from app.main.models.geb.validation import Validation 


flask_bcrypt = Bcrypt()
# cette liste contient les variables urls spécifiques qui doivent etre traitées séparément dans les génériques
black_listed_params=["leStatut","entite_id","budget_id","typeCourrierArrivee_id","lesConcernes","typeCourrierDepart_id","sousTypeCourrierArrivee_id","sousTypeCourrierDepart_id","estCloture"\
                     ,"typeDocument_id","package","classe","userId","lastRecords","start","limit","ids","callback"\
                    ,"page","_dc","controller","format","action","node","debut","vue","sousTypeDocument_id","parcoursEnProfondeur","query",\
                    "sortField","filters","sortOrder","multiSortMeta","rows","first","pageCount","statuts"]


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




def verifier_et_cloturer_interim(app):
    logging.info("[interim] Démarrage de la clôture automatique des intérims")
    try:
        with app.app_context():
            now = datetime.now().date()
            #interims = db.session.query(Interim).filter(Interim.fin <= now, Interim.cloture == 0 ).all()
            #interims = db.session.query(Interim).filter( Interim.fin < now,Interim.cloture == 0 ).all()
            interims= db.session.query(Interim).from_statement(text("SELECT * FROM generic_interim WHERE fin<=:dateFin and cloture=0")).params(dateFin=now).all()
            #recuperer l'id de la SE
            user_se= db.session.query(Utilisateur).filter_by(appellation="SE").first()

            if user_se:
                for interim in interims:
                    #remettre les instanceOrdonnancement et instanceEngagement à la SE et les retirer de l'interimaire
                    lesid_engagements=copy.deepcopy (interim.utilisateur.instanceEngagement.split("-"))
                    for idEngagment in  lesid_engagements:
                        if(idEngagment!="" and '-'+str(idEngagment)+'-' not in  user_se.instanceEngagement):
                            user_se.instanceEngagement+=str(idEngagment)+"-"

                        interim.utilisateur.instanceEngagement=interim.utilisateur.instanceEngagement.replace('-'+str(idEngagment)+'-','-')
                        #remettre l'id de la SE dans les validations en lien avec les engagements en instance
                        validationEng=db.session.query(Validation).filter_by(depense_id=idEngagment,utilisateur_id=interim.personneInterim).first()
                        if validationEng:
                            validationEng.utilisateur_id=user_se.id
                            db.session.add(validationEng)
                    lesid_ordon=copy.deepcopy (interim.utilisateur.instanceOrdonnancement.split("-"))
                    for idOrdon in  lesid_ordon:
                        if(idOrdon!="" and '-'+str(idOrdon)+'-' not in  user_se.instanceOrdonnancement):
                            user_se.instanceOrdonnancement+=str(idOrdon)+"-"

                        interim.utilisateur.instanceOrdonnancement=interim.utilisateur.instanceOrdonnancement.replace('-'+str(idOrdon)+'-','-')
                        #remettre l'id de la SE dans les validations en lien avec les  ordonnancements en instance
                        validationOrd=db.session.query(Validation).filter_by(imputation_id=idOrdon,utilisateur_id=interim.personneInterim ).first()
                        if validationOrd:
                            validationOrd.utilisateur_id=user_se.id
                            db.session.add(validationOrd)

                    #RETIRER l'interimaire au groupe ORDONNATEUR et y mettre la SE
                    groupOrdonnateur=db.session.query(Groupe).filter_by(code="ORD").first()
                    if groupOrdonnateur:
                        if interim.utilisateur in groupOrdonnateur.utilisateur_collection:
                            groupOrdonnateur.utilisateur_collection.remove(interim.utilisateur)
                        if user_se not in groupOrdonnateur.utilisateur_collection:
                            groupOrdonnateur.utilisateur_collection.append(user_se)
                        db.session.add(groupOrdonnateur)
                    #retirer l'interimaire de groupe ORDONNANCEMENT==IMPUTATION et y remettre SE
                    groupOrd=db.session.query(Groupe).filter_by(code="VIMP").first()
                    if groupOrd:
                        if interim.utilisateur in groupOrd.utilisateur_collection:
                            groupOrd.utilisateur_collection.remove(interim.utilisateur)
                        if user_se not in groupOrd.utilisateur_collection:
                            groupOrd.utilisateur_collection.append(user_se)

                    #Retirer l'interimaire au groupe ENGAGEMENT DEPENSE et y remettre la SE
                    groupDep=db.session.query(Groupe).filter_by(code="VDEP").first()
                    if groupDep:
                        if interim.utilisateur in groupDep.utilisateur_collection:
                            groupDep.utilisateur_collection.remove(interim.utilisateur)
                        if user_se not in groupDep.utilisateur_collection:
                            groupDep.utilisateur_collection.append(user_se)
                        db.session.add(groupDep)
                    #retirer l'interimaire du groupe SE
                    groupSE=db.session.query(Groupe).filter_by(code="SE").first()
                    if groupSE:
                        if interim.utilisateur in groupSE.utilisateur_collection:
                            groupSE.utilisateur_collection.remove(interim.utilisateur)

                    #retirer la fonction SE à l'interimaire
                    fonctionInterim=db.session.query(Fonction).filter_by(code=interim.codeFonction).first()
                    if fonctionInterim:
                        interim.utilisateur.fonction= fonctionInterim

                    interim.cloture = 1
                    db.session.add(user_se)
                    db.session.add(interim)
                    db.session.add(groupOrd)
                    db.session.add(groupSE)
                    print(f"✅ Intérim terminé pour l'utilisateur {interim.utilisateur.getNoms()} à {now}")

                db.session.commit()
                logging.info(f"[interim] Clôture terminée pour {now}")
    except Exception as e:
        logging.error(f"[interim] Erreur lors de la clôture: {e}", exc_info=True)

    

