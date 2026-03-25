from flask import current_app, request

from app.main.services import GebService

from flask import Blueprint

from ..config import Config

routegeb = Blueprint(name='routegeb',import_name=__name__,url_prefix=str(Config.ROUTE_PREFIX)+'/geb')



@routegeb.route('/ajouterBudget',methods=['POST','GET'])
def ajouterBudget():
    return GebService.save_budget(request.form)

@routegeb.route('/invaliderBudget',methods=['POST','GET'])
def invaliderBudget():
    return GebService.invalider_budget(request.form)

@routegeb.route('/supprimerBudget',methods=['POST','GET'])
def supprimerBudget():
    return GebService.delete_budget(request.form)

@routegeb.route('/affecterCompteAuxPrevisions',methods=['POST','GET'])
def affecterCompteAuxPrevisions():
    return GebService.affect_compte_prevision(request.form)

@routegeb.route('/affecterProgrammeAuxPrevisions',methods=['POST','GET'])
def affecterProgrammeAuxPrevisions():
    return GebService.affect_programme_prevision(request.form)

@routegeb.route('/affecterProgrammeAuxActivitesPlanAction',methods=['POST','GET'])
def affecterProgrammeAuxActivitesPlanAction():
    return GebService.affect_programme_ExecutionPlanstrategique(request.form)

@routegeb.route('/importerPrevisionBudgetaire',methods=['POST','GET'])
def importerPrevisionBudgetaire():
    return GebService.importer_previsions(request)

@routegeb.route('/affecterComptesAuBudget',methods=['POST','GET'])
def affecterComptesAuBudget():
    return GebService.affect_compte_budget(request.form)

@routegeb.route('/montantEnLettre')
def montantEnLettre():
    return GebService.montant_en_lettre(request.args)

@routegeb.route('/ajouterDepense',methods=['POST','GET'])
def ajouterDepense():
    return GebService.save_new_depense(request.form)

@routegeb.route('/modifierDepense',methods=['POST','GET'])
def modifierDepense():
    return GebService.save_Update_depense(request.form)

@routegeb.route('/ajouterDetailsDepense',methods=['POST','GET'])
def ajouterDetailsDepense():
    return GebService.save_new_details_depense(request.form)

@routegeb.route('/modifierDetailsDepense',methods=['POST','GET'])
def modifierDetailsDepense():
    return GebService.save_update_details_depense(request.form)

@routegeb.route('/ajouterCollectifBudgetaire',methods=['POST','GET'])
def ajouterCollectifBudgetaire():
    return GebService.save_new_collectif_budgetaire(request.form)

@routegeb.route('/modifierCollectifBudgetaire',methods=['POST','GET'])
def modifierCollectifBudgetaire():
    return GebService.save_update_collectif_budgetaire(request.form)

@routegeb.route('/soumettreCollectifBudgetaire',methods=['POST','GET'])
def soumettreCollectifBudgetaire():
    return GebService.soumettre_collectif(request.form)

@routegeb.route('/soumettreDepense',methods=['POST','GET'])
def soumettreDepense():
    return GebService.soumettre_depense(request.form)

@routegeb.route('/getMesInfosBadges')
def getMesInfosBadges():
    return GebService.get_MesStats_budget(request.args)

@routegeb.route('/listerMesCollectifsBudgetairesAvalider')
def listerMesCollectifsBudgetairesAvalider():
    return GebService.get_MesCollectifsBudgetairesAvalider(request.args)

@routegeb.route('/listerMesDepensesAvalider')
def listerMesDepenseAvalider():
    return GebService.get_MesDepensesAvalider(request.args)

@routegeb.route('/listerMesImputationsAvalider')
def listerMesImputationsAvalider():
    return GebService.get_MesImputationsAvalider(request.args)

@routegeb.route('/statuerCollectifBudgetaire',methods=['POST','GET'])
def statuerCollectifBudgetaire():
    return GebService.faire_validation(request.form)

@routegeb.route('/statuerVirementBudgetaire',methods=['POST','GET'])
def statuerVirementBudgetaire():
    return GebService.faire_validation(request.form)

@routegeb.route('/statuerDepense',methods=['POST','GET'])
def statuerDepense():
    return GebService.faire_validation(request.form)

@routegeb.route('/integrerSignature',methods=['POST','GET'])
def integrerSignature():
    return GebService.integrer_signature(request)

@routegeb.route('/integrerVisa',methods=['POST','GET'])
def integrerVisa():
    return GebService.integrer_visa(request)

@routegeb.route('/integrerPieceComptable',methods=['POST','GET'])
def integrerPieceComptable():
    return GebService.save_document_facture(request)

@routegeb.route('/ajouterImputation',methods=['POST','GET'])
def ajouterImputation():
    return GebService.save_new_imputation(request.form)

@routegeb.route('/modifierImputation',methods=['POST','GET'])
def modifierImputation():
    return GebService.save_update_imputation(request.form)

@routegeb.route('/ajouterFacture',methods=['POST','GET'])
def ajouterFacture():
    return GebService.save_new_facture(request.form)

@routegeb.route('/supprimerFacture',methods=['POST','GET'])
def supprimerFacture():
    return GebService.delete_facture(request.form)

@routegeb.route('/supprimerDetailsEngagement',methods=['POST','GET'])
def supprimerDetailsEngagement():
    return GebService.delete_details_depense(request.form)

@routegeb.route('/modifierFacture',methods=['POST','GET'])
def modifierFacture():
    return GebService.save_update_facture(request.form)

@routegeb.route('/soumettreImputation',methods=['POST','GET'])
def soumettreImputation():
    return GebService.soumettre_imputation(request.form)

@routegeb.route('/statuerImputation',methods=['POST','GET'])
def statuerImputation():
    return GebService.faire_validation(request.form)



@routegeb.route('/importerCompte',methods=['POST','GET'])
def importerCompte():
    return GebService.importer_compte(request)

@routegeb.route('/importerBudget',methods=['POST','GET'])
def importerBudget():
    return GebService.importer_budget(request)

""" @routegeb.route('/affecterPlanStrategiqueAuxBudgets',methods=['POST','GET'])
def affecterPlanStrategiqueAuxBudgets():
    return GebService.affect_plan_startegique_budget(request.form) """

@routegeb.route('/importerLignesPlanStrategique',methods=['POST','GET'])
def importerPlanStrategique():
    return GebService.importer_plan_strategique(request)

@routegeb.route('/appliquerTauxMarge',methods=['POST','GET'])
def appliquerTauxMarge():
    return GebService.appliquer_taux_ligneBudgetaire(request.form)



@routegeb.route('/annulerDepense',methods=['POST','GET'])
def annulerDepense():
    return GebService.annuler_depense(request.form)

@routegeb.route('/importerAutresPrevisions',methods=['POST','GET'])
def importerAutresPrevisions():
    return GebService.importer_autres_previsions(request)

@routegeb.route('/genererEcriture',methods=['POST','GET'])
def genererEcriture():
    return GebService.generer_ecriture(request.args)

@routegeb.route('/reinitialiserLigneBudgetaire')
def reinitialiserLigneBudgetaire():
    return GebService.reset_ligne_budgetaires(request.args)

@routegeb.route('/rattacherCourrierFacture')
def rattacherCourrierFacture():
    return GebService.rattacher_courrierFacture(request.args)

@routegeb.route('/televerserPiecesComptables',methods=['POST','GET'])
def televerserPiecesComptables():
    return GebService.ajout_pieceComptable(request)

@routegeb.route('/associerCourrierPiecesComptables',methods=['POST','GET'])
def associerCourrierPiecesComptables():
    return GebService.associer_courrier_pieceComptable(request.form)

@routegeb.route('/reporterLignesBudgetaires',methods=['POST','GET'])
def reporterLignesBudgetaires():
    return GebService.report_ligne(request.form)

#***********************************************************

@routegeb.route('/affecterActivitesLigne',methods=['POST','GET'])
def affecterActivitesLigne():
    return GebService.affect_lignePlanstrategiques_ligneBudgetaire(request.form)

@routegeb.route('/affecterActivitesAuxPrevisions',methods=['POST','GET'])
def affecterActivitesAuxPrevisions():
    return GebService.affect_ExecutionPlanstrategique_previsions(request.form)

@routegeb.route('/modifierProgrammesLigne',methods=['POST','GET'])
def modifierProgrammesLigne():
    return GebService.modifier_programmes_ligne(request.form)

@routegeb.route('/changerStatutLignePlan',methods=['POST','GET'])
def changerStatutLignePlan():
    return GebService.changer_statut_lignePlan(request.form)

@routegeb.route('/changerStatutPlanAction',methods=['POST','GET'])
def changerStatutPlanAction():
    return GebService.changer_Statut_PlanAction(request.form)

@routegeb.route('/libererOrdonnancement',methods=['POST','GET'])
def libererOrdonnancement():
    return GebService.liberer_Ordonnancement(request.form) 

@routegeb.route('/libererEngagement',methods=['POST','GET'])
def libererEngagement():
    return GebService.liberer_Engagement(request.form)

@routegeb.route('/annulerOrdonnancement',methods=['POST','GET'])
def annulerOrdonnancement():
    return GebService.annuler_ordonnancement(request.form)

@routegeb.route('/reporterActivitesSurBudget',methods=['POST','GET'])
def reporterActivitesSurBudget():
    return GebService.reporter_activitesSurBudget(request.form)

@routegeb.route('/verifierInfosBudget',methods=['POST','GET'])
def verifierInfosBudget():
    return GebService.check_infos_validation_budget(request.form)

@routegeb.route('/importerDecisionBudget',methods=['POST','GET'])
def importerDecisionBudget():
    return GebService.save_decision(request)

@routegeb.route('/importerDecisionCollectif',methods=['POST','GET'])
def importerDecisionCollectif():
    return GebService.save_decision(request)

@routegeb.route('/instanceChezQui')
def instanceChezQui():
    return GebService.getInstanceChezQui(request.args)

@routegeb.route('/ajouterInterim',methods=['POST','GET'])
def ajouterInterim():
    return GebService.ajouter_interim(request.form) 

@routegeb.route('/annulerInterim',methods=['POST','GET'])
def annulerInterim():
    return GebService.annuler_interim(request.form) 

@routegeb.route('/appliquerTotalPrevision',methods=['POST','GET'])
def appliquerTotalPrevision():
    return GebService.appliquer_totalPrevision(request.form) 



@routegeb.route('/listerCourrierOfOrdonnancement')
def listerCourrierOfOrdonnancement():
    return GebService.lister_courrierOfOrdonnancement(request.args)