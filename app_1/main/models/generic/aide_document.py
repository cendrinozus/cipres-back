from ... import Base

class AideDocument(Base):
    """ Modèle AideDocument """
    __tablename__ = "generic_aide_document"

    def __repr__(self):
        return "[ AideDocument ] '{}'".format(self.nom)
    
