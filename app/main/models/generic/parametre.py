from ... import Base,db
from flask import current_app
from flask_mail import Mail



class Parametre(Base):
    """ Modèle Parametre """
    __tablename__ = "generic_parametre"

    def __repr__(self):
        return "<Parametre '{}'>".format(self.titre)
    
    def get_valeur(self):
        return db.session.query(Parametre).filter_by(code=self.code).first().valeur

    def SetMailInfos(self):
        mail = Mail()
        mail.init_app(current_app)
        infos_mail=db.session.query(Parametre).filter_by(code="P6").first().valeur.split(',')
        if (len(infos_mail)==6):
            current_app.config["MAIL_SERVER"] = infos_mail[0]
            current_app.config["MAIL_PORT"] = int(infos_mail[1])
            current_app.config["MAIL_USERNAME"] = infos_mail[2]
            current_app.config["MAIL_DEFAULT_SENDER"] = infos_mail[2]
            current_app.config["MAIL_PASSWORD"] = infos_mail[3]
            current_app.config["MAIL_USE_TLS"] = True
            current_app.config["MAIL_USE_SSL"] = False
            
        return mail