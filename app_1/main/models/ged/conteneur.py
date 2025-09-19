from ... import Base,relationship
from app.main.models.ged.document import Document

class Conteneur(Base):
    """ Modèle Conteneur """
    __tablename__ = "ged_conteneur"
    document_collection = relationship("Document")

    def __repr__(self):
        return "[ Conteneur ] '{}'".format(self.code)

