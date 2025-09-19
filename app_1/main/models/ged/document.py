from ... import Base, Table,Column,ForeignKey,relationship
from ..generic.groupe import Groupe

class Document(Base):
    """ Modèle Document"""
    __tablename__ = "ged_document"

    ged_document_groupes = Table('ged_document_groupes', Base.metadata,
    Column('Document_id', ForeignKey('ged_document.id')),
    Column('Groupe_id', ForeignKey('generic_groupe.id')))

    groupe_collection = relationship("Groupe",secondary=ged_document_groupes)


    def __repr__(self):
        return f"[ Document ] ID : {self.id} Nom : {self.nom} >"
        
    