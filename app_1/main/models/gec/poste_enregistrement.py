from ... import Base

class PosteEnregistrement(Base):
    """ Modèle PosteEnregistrement"""
    __tablename__ = "gec_poste_enregistrement"

    def __repr__(self):
        return "[ PosteEnregistrement '{}' ]".format(self.libelle)



