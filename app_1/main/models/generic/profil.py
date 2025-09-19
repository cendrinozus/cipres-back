from ... import Base,Table,Column,ForeignKey,PrimaryKeyConstraint,relationship
#from .groupe import Groupe

class Profil(Base):
    """ Modèle Profil """
    __tablename__ = "generic_profil"

    generic_profil_droits = Table('generic_profil_droits', Base.metadata,
                                Column('Profil_id', ForeignKey('generic_profil.id'), nullable=False),
                                Column('Droit_id', ForeignKey('generic_droit.id'), nullable=False),
                                PrimaryKeyConstraint('Profil_id', 'Droit_id')
                                )

    #groupe = db.relationship("Groupe")
    droit_collection = relationship("Droit",secondary=generic_profil_droits, backref='profils')
    

    def __repr__(self):
        return "[ Profil ] '{}'".format(self.nom)

