from ... import Base,Table,Column,ForeignKey,PrimaryKeyConstraint,relationship
from sqlalchemy.orm import  backref
#from .balance import Balance

""" gef_compte_balances = Table('gef_compte_balances', Base.metadata,
    Column('Compte_id', ForeignKey('gef_compte.id')),
    Column('Balance_id', ForeignKey('gef_balance.id')),
    PrimaryKeyConstraint('Compte_id', 'Balance_id')) """

class Compte(Base):
    """ Modèle Compte """
    __tablename__ = "gef_compte"


    """ balance_collection = relationship(Balance,secondary=gef_compte_balances, backref=backref('comptes',
                         uselist=True)) """
   

    def __repr__(self):
        return "[ Compte ] '{}'".format(self.libelle)
