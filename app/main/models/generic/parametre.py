from ... import Base,db
from flask import current_app
from flask_mail import Mail



class Parametre(Base):
    """ Modèle Parametre """
    __tablename__ = "generic_parametre"

    def __repr__(self):
        return "[ Parametre ] '{}'".format(self.code)
    
    def get_valeur(self):
        
        return db.session.query(Parametre).filter_by(code=self.code).first().valeur

    def SetMailInfos(self):
        mail = Mail()
        mail.init_app(current_app)
            
        return mail