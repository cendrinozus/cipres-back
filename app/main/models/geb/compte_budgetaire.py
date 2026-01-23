from ... import db, Base,ma,Table,Column,ForeignKey,relationship
from sqlalchemy.orm import  backref
from.programme import Programme
from app.main.models.geb.prevision_budgetaire import PrevisionBudgetaire 
from app.main.models.geb.ligne_prevision_budgetaire import LignePrevisionBudgetaire

class CompteBudgetaire(Base):
    __tablename__ = "geb_compte_budgetaire"

    geb_programme_comptebudgetaires = Table('geb_programme_comptebudgetaires', Base.metadata,
                                Column('Programme_id', ForeignKey('geb_programme.id'), nullable=False),
                                Column('CompteBudgetaire_id', ForeignKey('geb_compte_budgetaire.id'), nullable=False)
                                )

    programme_collection = relationship(Programme,secondary=geb_programme_comptebudgetaires, backref='comptebudgetaire_collection')

    
    def __repr__(self):
        return "[ CompteBudgetaire ] '{}'".format(self.libelle)
 

    def EffacerAnciennePrevision(self,budget_id ):
        previsions=db.session.query(PrevisionBudgetaire).filter_by(compteBudgetaire_id=self.id,budget_id=budget_id,estAutrePrevision=1).all()
        #on invalide les prevision de la ligne s'il y en a
        if(previsions):
            for prevision in previsions:
                #ON efface d'abord les lignes prevision
                db.session.query(LignePrevisionBudgetaire).filter_by(previsionBudgetaire_id =prevision.id).delete()
                prevision.statut="PROJET"
                db.session.merge(prevision)
            db.session.commit()        
        #ON efface les previsions    
        db.session.query(PrevisionBudgetaire).filter_by(compteBudgetaire_id=self.id,budget_id=budget_id,estAutrePrevision=1).delete()
        
        try:
            db.session.commit()
        except Exception :
            db.session.rollback()