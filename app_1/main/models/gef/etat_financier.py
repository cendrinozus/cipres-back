from ... import Base,ma,db

from app.main.models.gef.balance import Balance

class EtatFinancier(Base):
    __tablename__ = "gef_etat_financier"

    
    def __repr__(self):
        return "[ EtatFinancier ] '{}'".format(self.libelle)
    
    def EffacerAncienneBalance(self):
        db.session.query(Balance).filter_by(etatFinancier_id=self.id).delete()
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
 
