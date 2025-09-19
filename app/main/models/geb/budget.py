from ... import Base,ma,Table,Column,ForeignKey,relationship
from sqlalchemy.orm import  backref
from.programme import Programme

class Budget(Base):
    __tablename__ = "geb_budget"

    geb_budget_programmes = Table('geb_budget_programmes', Base.metadata,
                                Column('Programme_id', ForeignKey('geb_programme.id'), nullable=False),
                                Column('Budget_id', ForeignKey('geb_budget.id'), nullable=False)
                                )

    programme_collection = relationship(Programme,secondary=geb_budget_programmes, backref='budget_collection')


    def __repr__(self):
        return "[ Budget ] '{}'".format(self.libelle)
 
