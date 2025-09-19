from ... import Base,ma

#from app.main.model.generic.profil import profil.generic_profil_droits
class Droit(Base):
    """ Modèle Droit """
    __tablename__ = "generic_droit"

    #profils = db.relationship("Profil",secondary=generic_profil_droits, backref='droits')


    def __repr__(self):
        return "[ Droit ] '{}'".format(self.libelle)
 
