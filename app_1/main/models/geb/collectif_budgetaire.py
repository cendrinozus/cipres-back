from ... import Base,db
from datetime import datetime

class 	CollectifBudgetaire(Base):
    __tablename__ = "geb_collectif_budgetaire"

    
    def __repr__(self):
        return "[ CollectifBudgetaire ] '{}'".format(self.libelle)
 

    def get_modification(self,libelle,collectif):
        les_modifications=""
        if(libelle != self.libelle):
            les_modifications+= '<b>Libellé </b> : '+self.libelle+' -> '+libelle+'<br/>'
        if(collectif != int(self.collectif)):
            les_modifications+= '<b>Collectif </b> : '+str(self.collectif)+' -> '+str(collectif)+'<br/>'

        return les_modifications
    
    def canbeModified(self):
        if(self.statut in ["VALIDE","SOUMIS"]):
            return False
        return True
    
    def setMontantFinal(self, montantLigne):
        if(self.sens=="DEBIT"):
            self.montantFinal=float(montantLigne)-float(self.collectif)
        else:
            self.montantFinal=float(montantLigne)+float(self.collectif)

    
    def rejeterPropostionValidation(self,utilisateur):
        self.montantFinal=self.lignebudgetaire.montantDefinitif
        self.statut="REJETE"
        self.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Projet de Virement rejeté '+\
        ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'
        #ligne budgetaire
        
        if(self.sens=="CREDIT"):
            self.lignebudgetaire.montantDefinitif=self.lignebudgetaire.montantDefinitif- self.collectif
        else:
            self.lignebudgetaire.montantDefinitif=self.lignebudgetaire.montantDefinitif+ self.collectif
        save_changes(self)
        #pour le collectif de la ligne arrivee
        if(self.collectifBudgetaire2_id):
            collectif_arrive=db.session.query(CollectifBudgetaire).filter_by(id=self.collectifBudgetaire2_id).first()

            collectif_arrive.montantFinal=collectif_arrive.lignebudgetaire.montantDefinitif
            collectif_arrive.statut="REJETE"
            collectif_arrive.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Projet de Virement rejeté '+\
            ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'
            #ligne budgetaire
            if(collectif_arrive.sens=="CREDIT"):
                collectif_arrive.lignebudgetaire.montantDefinitif=collectif_arrive.lignebudgetaire.montantDefinitif- self.collectif
            else:
                collectif_arrive.lignebudgetaire.montantDefinitif=collectif_arrive.lignebudgetaire.montantDefinitif+ self.collectif
            save_changes(collectif_arrive)


    def accepterPropostionValidation(self,utilisateur):
        self.statut="VALIDE"
        self.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Projet de Virement validé '+\
        ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'
        #ligne budgetaire
        if(self.sens=="CREDIT"):
            self.lignebudgetaire.cumulCollectif+= self.collectif
        else:
            self.lignebudgetaire.cumulCollectif-= self.collectif
        save_changes(self)
        #pour le collectif de la ligne arrivee
        if(self.collectifBudgetaire2_id):
            collectif_arrive=db.session.query(CollectifBudgetaire).filter_by(id=self.collectifBudgetaire2_id).first()
            collectif_arrive.statut="VALIDE"
            collectif_arrive.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Projet de Collectif Budgétaire validé '+\
            ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'
             #ligne budgetaire
            if(self.sens=="CREDIT"):
                collectif_arrive.lignebudgetaire.cumulCollectif-= self.collectif
            else:
                collectif_arrive.lignebudgetaire.cumulCollectif+= self.collectif
            save_changes(collectif_arrive) 




def save_changes(data):
    db.session.merge(data)
    db.session.commit()