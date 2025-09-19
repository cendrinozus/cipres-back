from ... import Base,Table,Column,ForeignKey,PrimaryKeyConstraint,relationship
from sqlalchemy.orm import  backref
from .utilisateur import Utilisateur

generic_groupe_utilisateurs = Table('generic_groupe_utilisateurs', Base.metadata,
    Column('Groupe_id', ForeignKey('generic_groupe.id')),
    Column('Utilisateur_id', ForeignKey('generic_utilisateur.id')))

class Groupe(Base):
    """ Modèle Groupe """
    __tablename__ = "generic_groupe"


    utilisateur_collection = relationship(Utilisateur,secondary=generic_groupe_utilisateurs, backref=backref('employees',
                         uselist=True))
   

    def __repr__(self):
        return "[ Groupe ] '{}'".format(self.nom)
