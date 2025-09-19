from ... import Base,relationship
from app.main.models.ged.document import Document

class SousTypeDocument(Base):
    """ Modèle ParDocument"""
    __tablename__ = "ged_sous_type_document"
    #id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    document_collection=relationship('Document')


    def __repr__(self):
        return "[ Sous type de Document ] '{}'".format(self.nom)