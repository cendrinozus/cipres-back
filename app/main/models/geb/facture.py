from ... import Base,db
from app.main.models.geb.depense import Depense 
class Facture(Base):
    __tablename__ = "geb_facture"

    
    def __repr__(self):
        return "[ Facture ] '{}'".format(self.libelle)
    
    #permet de voir si la meme facture existe déja dans l'imputation (ordonnancement)
    def Existe(self):
        factures=db.session.query(Facture).filter_by(imputation_id=self.imputation_id,depense_id=self.depense_id).all()
 
        return len(factures)>0
    
    #permet de vérifier si  autre imputation (ordonnancement) en cours de validation posséde l'engagement (depense) de cette facture
    def PossedeOrdonnancementEncours(self):
        
        factures=db.session.query(Facture).filter_by(depense_id=self.depense_id).all()
        for facture in factures:
            if facture.imputation.statut in ["SOUMIS","COMPTA"]:
                return True

        return False
    
    #vérifie si la dépense de la facture est déja ordonnancée en totalité
    def EstTotalementOrdonnance(self):
        
        la_depense=db.session.query(Depense).filter_by(id=self.depense_id).first()
        if la_depense and la_depense.cumulImputation>=la_depense.montant:
            return True

        return False

