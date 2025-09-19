from ... import Base

class Demande(Base):
    """ Modèle Conteneur """
    __tablename__ = "ged_demande"

    def __repr__(self):
        return "[ Demande ] '{}'".format(self.id)

