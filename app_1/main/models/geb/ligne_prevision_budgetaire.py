from ... import Base,ma

class LignePrevisionBudgetaire(Base):
    __tablename__ = "geb_ligne_prevision_budgetaire"

    
    def __repr__(self):
        return "[ LignePrevisionBudgetaire ] '{}'".format(self.designation)
 
    def set_quantite_prix_montant(self,qte,pu,mont):
        try:
            self.quantite=float(qte)
        except:
            self.quantite=0
        try:
            self.prixUnitaire=float(pu)
        except:
            self.prixUnitaire=0
        try:
            self.montant=float(mont)
        except:
            self.montant=0