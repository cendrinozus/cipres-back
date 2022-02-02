from ... import Base

class Formulaire(Base):
    """ Modèle Formulaire """
    __tablename__ = "generic_formulaire"


    def __repr__(self):
        return "<Formulaire '{}'>".format(self.libelle)
