from ... import Base,relationship
from app.main.models.ged.document import Document

class TypeDocument(Base):
    """ Modèle ParDocument"""
    __tablename__ = "ged_type_document"
    document_collection=relationship('Document')
    soustypedocument_collection=relationship('SousTypeDocument')


    def __repr__(self):
        return "[ Type de Document ] '{}'".format(self.nom)

