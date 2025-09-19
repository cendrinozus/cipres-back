from app.main.models.GenericSchema import GenericSchema
from app.main.models.generic.droit import Droit
from app.main.models.generic.parametre import Parametre
from io import BytesIO
import mimetypes
from ... import Base,db
import datetime
import jwt
from app.main.models.generic.liste_noire_jeton import ListeNoireJeton
from app.main.models.gec.piece_jointe import PieceJointe 
from ...config import key
from flask_mail import Message
from flask import current_app
import magic

#from .profil import Profil
from sqlalchemy import false, text

class Utilisateur(Base):
    """ Modèle  Utilisateur """
    __tablename__ = "generic_utilisateur"

    
    #document = db.relationship("Document")

    def droits(self,ColonneAffichee=''):
        drts=db.session.query(Droit).from_statement(text(f'CALL psDroitsOfUtilisateur({self.id} )')
        ).all()
        d=[]
        #Si ColonneAffichee='ALL', on affiche toutes les colonnes, si C on affiche les code sinon code:menu
        if ColonneAffichee=='ALL':
            d=drts
        else:
            for droit in drts:
                d.append(droit.code if ColonneAffichee=='C' else  droit.code+":"+droit.menu)
     
        return d

    def check_password(self, password):
        return self.motDePasse==password


    def getEntite(self):
        if(self.fonction):
            return self.fonction.entite.id
        return None

    def encode_auth_token(self, user_id):
        """
        Génération du jeton d\'authentification'
        :return: string
        """
        try:
            payload = {
                'exp': datetime.datetime.utcnow() + datetime.timedelta(days=1, seconds=5),
                'iat': datetime.datetime.utcnow(),
                'sub': user_id
            }
            return jwt.encode(
                payload,
                key,
                algorithm='HS256'
            )
        except Exception as e:
            return e


    @staticmethod  
    def decode_auth_token(auth_token):
        """
        Decode le jeton d\'authentification
        :param auth_token:
        :return: integer|string
        """
        try:
            payload = jwt.decode(auth_token, key)
            is_blacklisted_token = ListeNoireJeton.check_blacklist(auth_token)
            if is_blacklisted_token:
                return 'Jeton banni. Reconnectez-vous svp.'
            else:
                return payload['sub']
        except jwt.ExpiredSignatureError:
            return 'Signature expirée. Reconnectez-vous svp.'
        except jwt.InvalidTokenError:
            return 'Token invalide. Reconnectez-vous svp.'

    def __repr__(self):
        return f"[ User ] {self.login}"

    def getNoms(self):
        return f'{self.civilite} {self.nom} {self.prenoms}'

    def Send_Mail_Document(self,sousTypeDocument_id,les_Docs_to_send_by_mail):
        mail=Parametre().SetMailInfos()#parametre smpt mail depuis la class Parametre
        msg = Message("Information d'archivage--Chargement de document")
        utilisateurs=db.session.query(Utilisateur).from_statement(text("SELECT U.* FROM \
        ged_sous_type_document S JOIN generic_droit GD ON S.codeDroit=GD.code \
        JOIN generic_profil_droits PD ON GD.id=PD.Droit_id JOIN generic_profil P ON PD.Profil_id=P.id \
        JOIN generic_groupe GG ON GG.profil_id=P.id JOIN generic_groupe_utilisateurs GU ON GU.Groupe_id=GG.id \
        JOIN generic_utilisateur U ON U.id=GU.Utilisateur_id WHERE S.id=:sousType_id")).params(sousType_id=sousTypeDocument_id).all()
        if utilisateurs:
            for user in utilisateurs:
                if(user.email):
                    msg.add_recipient(user.email)

        msg.html = f"<b>Le(s) document(s): <br/> {les_Docs_to_send_by_mail} est (sont) chargé(s) par '{self.getNoms()}' et prêt(s) pour consultation.</b>"
        try:
            mail.send(msg)
        except Exception as e:
            return {"success":False}
        return {"success":True}

    def Send_Mail_Document_transferes(self,sousTypeDocument_id,les_Docs_to_send_by_mail,conteneur):
        mail=Parametre().SetMailInfos()#parametre smpt mail depuis la class Parametre
        msg = Message("Information d'archivage--Transfert de document")
        utilisateurs=db.session.query(Utilisateur).from_statement(text("SELECT U.* FROM \
        ged_sous_type_document S JOIN generic_droit GD ON S.codeDroit=GD.code \
        JOIN generic_profil_droits PD ON GD.id=PD.Droit_id JOIN generic_profil P ON PD.Profil_id=P.id \
        JOIN generic_groupe GG ON GG.profil_id=P.id JOIN generic_groupe_utilisateurs GU ON GU.Groupe_id=GG.id \
        JOIN generic_utilisateur U ON U.id=GU.Utilisateur_id WHERE S.id=:sousType_id")).params(sousType_id=sousTypeDocument_id).all()
        if utilisateurs:
            for user in utilisateurs:
                if(user.email):
                    msg.add_recipient(user.email)

        msg.html = f"<b>Le(s) document(s): <br/> {les_Docs_to_send_by_mail} est (sont) transferé(s) dans le nouveau conteneur <font color=\"#FF0000\" >{conteneur.code}</font>  par '{self.getNoms()}'.</b>"
        try:
            mail.send(msg)
        except Exception as e:
            return {"success":False}
        return {"success":True}

    def Send_Mail_Requete_Document(self,utilisateur,document):
        mail=Parametre().SetMailInfos()#parametre smpt mail depuis la class Parametre
        msg = Message("Demande de document physique")
        utilisateurs=db.session.query(Utilisateur).from_statement(text("SELECT U.* FROM \
        generic_profil P JOIN generic_groupe GG ON GG.profil_id=P.id JOIN generic_groupe_utilisateurs GU ON GU.Groupe_id=GG.id \
        JOIN generic_utilisateur U ON U.id=GU.Utilisateur_id WHERE UPPER(P.nom) LIKE '%ARCHIVISTE%'")).all()
        if utilisateurs:
            for user in utilisateurs:
                if(user.email):
                    msg.add_recipient(user.email)

        msg.html = f"Veuillez rechercher l'archive physique du document suivant pour <b> {utilisateur.getNoms()} :</b> <br/>\
            <b>- Titre:</b> {document.titre} <br/> <b>- Nom:</b> {document.nom} <br/> <b>- Conteneur:</b> {document.conteneur.code}"
        try:
            mail.send(msg)
        except Exception as e:
            return {"success":False}
        return {"success":True}


    def Send_Mail_New_Password(self):
        mail=Parametre().SetMailInfos()#parametre smpt mail depuis la class Parametre
        msg = Message("Information de votre compte")
        if(self.email):
            msg.add_recipient(self.email)
            msg.html = f"<b>Le mot de passe de votre compte GedCIPRES est : '{self.motDePasse}' .</b>"
            try:
                mail.send(msg)
                return True
            except Exception as e:
                print(e)
                return False
        return False 


    def Send_Mail_Courrier(self,UPLOAD_FOLDER,emails,objet,idsPiecesJointes,message,COURRIER_URL):
        mail=Parametre().SetMailInfos()#parametre smpt mail depuis la class Parametre
        msg = Message(objet)
        #ajout du courrier
        try:
            mime=magic.from_file(COURRIER_URL, mime=True)
            with current_app.open_resource(COURRIER_URL) as fp: 
                msg.attach(COURRIER_URL.split('/')[-1], mime, fp.read())
        except:
            pass
        #récupération des ulrs des pièce jointe des courriers et ajout comme piece du mail
        #for idpj in idsPiecesJointes:
        for idpj in idsPiecesJointes.split(","):    
            if(idpj):
                pj=db.session.query(PieceJointe).filter_by(id=idpj).first()
                #mime = mimetypes.guess_type(UPLOAD_FOLDER+pj.url)[0]
                mimepj=magic.from_file(UPLOAD_FOLDER+pj.url, mime=True)
                with current_app.open_resource(UPLOAD_FOLDER+pj.url) as fp: 
                    msg.attach(pj.url, mimepj, fp.read())
                                    
        #ajout des destinataires
        for email in emails.split(','):
            if(email):
                msg.add_recipient(email)
            

        msg.html= message
        
        try:
            mail.send(msg)
        except Exception as e:
            return False
        return True

