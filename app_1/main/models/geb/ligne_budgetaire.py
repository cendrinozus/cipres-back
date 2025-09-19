from ... import Base
from app.main.models.geb.collectif_budgetaire import CollectifBudgetaire 



class LigneBudgetaire(Base):
    __tablename__ = "geb_ligne_budgetaire"

    
    
    def __repr__(self):
        return "[ LigneBudgetaire ] '{}'".format(self.montant)
    
   
    
    def cheick_collectif_non_valide(self):
        for collectif in self.collectifbudgetaire_collection:
            if(collectif.statut in ["PROJET","SOUMIS"]):
                return True

        return False
    
    def cheick_disponibilite(self,collectif,sens):
        val=True
        new_montant=0
        if(sens=="DEBIT"):
            new_montant=self.montantDefinitif-collectif
        else:
            new_montant=self.montantDefinitif+collectif
        
        if(new_montant<self.montantDefinitif and new_montant<self.cumulEngagement):
            val=False
        return val
    
    def cheick_disponibilite_permutation(self,montant2):
        val=True
        if(montant2<self.montantDefinitif and montant2<self.cumulEngagement):
            val=False
        return val
 
