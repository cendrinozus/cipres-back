from ... import db
from sqlalchemy import text
from app.main.models.generic.utilisateur import Utilisateur
from app.main.models.geb.prevision_budgetaire import PrevisionBudgetaire 
from app.main.models.geb.ligne_prevision_budgetaire import LignePrevisionBudgetaire

class FicheBesoin():
    def __init__(self,nom=None):
        self.nom=nom

    
    def __repr__(self):
        return "[ FicheBesoin ] '{}'".format(self.nom)
    
    def getUtilisateur(self):
        requete="SELECT * FROM generic_utilisateur WHERE CONCAT(nom,' ',prenoms)=:noms"
        
        return db.session.query(Utilisateur).from_statement(text(requete)).params(noms=self.nom).first() 
    
    def EffacerAnciennePrevision(self,budget_id,employe_id):
        previsions=db.session.query(PrevisionBudgetaire).filter_by(employe_id=employe_id,budget_id=budget_id).all()
        #ON efface d'abord les lignes prevision
        for prevision in previsions:
            db.session.query(LignePrevisionBudgetaire).filter_by(previsionBudgetaire_id =prevision.id).delete()
            
        db.session.query(PrevisionBudgetaire).filter_by(employe_id=employe_id,budget_id=budget_id).delete()
        
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
        
 
