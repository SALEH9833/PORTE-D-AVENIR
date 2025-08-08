# gestion_inscriptions/views.py
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Q
from django.views.decorators.csrf import ensure_csrf_cookie
from .models import Campus, Classe, Eleve, Document, Message, ProfilUtilisateur
from django.http import JsonResponse
from django.http import HttpResponse
import openpyxl
from openpyxl.utils import get_column_letter
# ==============================================================================
# VUES D'AUTHENTIFICATION ET D'INSCRIPTION
# ==============================================================================

def vue_inscription(request):
    campus_list = Campus.objects.all()
    classes = Classe.objects.select_related('campus').all()
    context = {'campus_list': campus_list, 'classes': classes}

    if request.method == 'POST':
        prenom = request.POST.get('prenom')
        nom = request.POST.get('nom')
        email = request.POST.get('email')
        mot_de_passe = request.POST.get('password')
        mot_de_passe2 = request.POST.get('password2')
        id_classe = request.POST.get('classe')
        type_eleve = request.POST.get('type_eleve')
        id_campus = request.POST.get('campus')

        if not all([prenom, nom, email, mot_de_passe, mot_de_passe2, id_classe, type_eleve, id_campus]):
            messages.error(request, "Erreur : Veuillez remplir tous les champs.")
            return render(request, 'gestion_inscriptions/registration.html', context)
        
        if mot_de_passe != mot_de_passe2:
            messages.error(request, "Les mots de passe ne correspondent pas.")
            return render(request, 'gestion_inscriptions/registration.html', context)

        if User.objects.filter(email=email).exists():
            messages.error(request, f"L'adresse e-mail '{email}' est déjà utilisée.")
            return render(request, 'gestion_inscriptions/registration.html', context)

        nouvel_utilisateur = None
        try:
            nouvel_utilisateur = User.objects.create_user(
                username=email, email=email, password=mot_de_passe,
                first_name=prenom, last_name=nom
            )
            ProfilUtilisateur.objects.create(utilisateur=nouvel_utilisateur)
            classe_choisie = Classe.objects.get(id=id_classe)
            campus_choisi = Campus.objects.get(id=id_campus)
            
            if classe_choisie.campus != campus_choisi:
                raise ValueError("La classe et le campus sélectionnés ne correspondent pas.")

            Eleve.objects.create(
                utilisateur=nouvel_utilisateur, classe_postulee=classe_choisie,
                prenom=prenom, nom=nom, type_eleve=type_eleve, campus=campus_choisi
            )
        except Exception as e:
            if nouvel_utilisateur is not None:
                nouvel_utilisateur.delete()
            messages.error(request, f"Une erreur est survenue : {e}")
            return render(request, 'gestion_inscriptions/registration.html', context)

        messages.success(request, "Compte créé avec succès ! Vous pouvez maintenant vous connecter.")
        return redirect('connexion')

    return render(request, 'gestion_inscriptions/registration.html', context)

@ensure_csrf_cookie
def vue_connexion(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        mot_de_passe = request.POST.get('password')
        remember_me = request.POST.get('remember-me')
        
        utilisateur = authenticate(request, username=email, password=mot_de_passe)

        if utilisateur is not None:
            login(request, utilisateur)
            if remember_me:
                request.session.set_expiry(1209600)
            else:
                request.session.set_expiry(0)
            
            if utilisateur.is_superuser:
                return redirect('dashboard_admin')
            if hasattr(utilisateur, 'classes_enseignees') and utilisateur.classes_enseignees.exists():
                return redirect('dashboard_professeur')
            return redirect('dashboard_eleve')
        else:
            messages.error(request, "Email ou mot de passe incorrect.")

    return render(request, 'gestion_inscriptions/login.html')

@login_required
def deconnexion_vue(request):
    logout(request)
    messages.success(request, "Vous avez été déconnecté.")
    return redirect('connexion')

# ==============================================================================
# VUES DES TABLEAUX DE BORD (Finales)
# ==============================================================================

@login_required
def tableau_de_bord_eleve(request):
    try:
        eleve_connecte = request.user.eleve
        context = {
            'eleve': eleve_connecte, 'classe_inscrite': eleve_connecte.classe_postulee,
            'autres_classes': Classe.objects.exclude(id=eleve_connecte.classe_postulee.id) if eleve_connecte.classe_postulee else Classe.objects.all(),
            'is_professeur': False
        }
        # Logique de notification
        date_limite = "15 Septembre 2025"
        if eleve_connecte.statut_inscription == 'ACCEPTE':
            context['notification'] = {'type': 'success', 'titre': 'Félicitations !', 'message': f"Votre candidature est acceptée. Finalisez votre inscription avant le {date_limite}."}
        elif eleve_connecte.statut_inscription == 'REFUSE':
            context['notification'] = {'type': 'error', 'titre': 'Information Candidature', 'message': "Nous ne pouvons donner une suite favorable à votre candidature."}
    except Eleve.DoesNotExist:
        context = {'eleve': None, 'classe_inscrite': None, 'autres_classes': Classe.objects.all(), 'is_professeur': False}
    return render(request, 'gestion_inscriptions/student_dashboard.html', context)

@login_required
def tableau_de_bord_professeur_vue(request):
    try: campus_prof = request.user.profil.campus
    except (ProfilUtilisateur.DoesNotExist, AttributeError): campus_prof = None
    if not campus_prof:
        messages.error(request, "Vous n'êtes assigné à aucun campus.")
        return redirect('connexion')

    context = {'campus': campus_prof, 'is_professeur': True}
    return render(request, 'gestion_inscriptions/prof_dashboard.html', context)

@login_required
def dashboard_professeur_vue(request):
    """
    Vue pour la page d'accueil (Dashboard) du professeur.
    """
    is_professeur = hasattr(request.user, 'classes_enseignees') and request.user.classes_enseignees.exists()
    if not is_professeur:
        messages.error(request, "Accès réservé aux professeurs.")
        return redirect('connexion')

    context = {
        'is_professeur': True,
    }
    return render(request, 'gestion_inscriptions/prof_dashboard.html', context)


@login_required
def prof_students_list_vue(request):
    """
    Vue pour la page "Mes Élèves" du professeur.
    """
    is_professeur = hasattr(request.user, 'classes_enseignees') and request.user.classes_enseignees.exists()
    if not is_professeur:
        messages.error(request, "Accès réservé aux professeurs.")
        return redirect('connexion')
        
    classes_enseignees = request.user.classes_enseignees.all()
    
    eleves = Eleve.objects.filter(
        classe_postulee__in=classes_enseignees, 
        statut_inscription='ACCEPTE'
    ).order_by('nom', 'prenom')

    context = {
        'eleves': eleves, 
        'is_professeur': True
    }
    return render(request, 'gestion_inscriptions/prof_students_list.html', context)


@login_required
def prof_classes_list_vue(request):
    """
    Vue pour la page "Mes Classes" du professeur.
    """
    is_professeur = hasattr(request.user, 'classes_enseignees') and request.user.classes_enseignees.exists()
    if not is_professeur:
        messages.error(request, "Accès réservé aux professeurs.")
        return redirect('connexion')
        
    classes_enseignees = request.user.classes_enseignees.all().prefetch_related('eleves')
    
    context = {
        'classes_enseignees': classes_enseignees, 
        'is_professeur': True
    }
    return render(request, 'gestion_inscriptions/prof_classes_list.html', context)
@login_required
def tableau_de_bord_admin_vue(request):
    if not request.user.is_superuser:
        messages.error(request, "Accès réservé à l'administration.")
        return redirect('connexion')

    campus_list = Campus.objects.all().order_by('nom')
    campus_avec_candidats = []
    for campus in campus_list:
        candidats_du_campus = Eleve.objects.filter(
            type_eleve='NOUVEAU', campus=campus
        ).select_related('classe_postulee').order_by('classe_postulee__nom', 'nom')
        
        if candidats_du_campus.exists():
            campus_avec_candidats.append({'campus': campus, 'candidats': candidats_du_campus})

    context = {
        'admin': request.user, 'campus_avec_candidats': campus_avec_candidats, 'is_admin': True,
    }
    return render(request, 'gestion_inscriptions/dashboard_admin.html', context)

# ==============================================================================
# VUE POUR LA SOUMISSION DE DOCUMENTS
# ==============================================================================

@login_required
def soumission_documents_vue(request):
    try:
        eleve = request.user.eleve
    except Eleve.DoesNotExist:
        messages.error(request, "Profil élève non trouvé.")
        return redirect('connexion')

    if request.method == 'POST':
        # ✅ RÉCUPÉRER ET SAUVEGARDER LA DATE DE NAISSANCE
        date_naissance_str = request.POST.get('date_naissance')
        if date_naissance_str:
            eleve.date_naissance = date_naissance_str
            # Le statut est mis à jour en même temps que l'upload des fichiers
        
        # Traitement des fichiers (ne change pas)
        fichiers_soumis = False
        for type_doc_code, _ in Document.TYPE_CHOICES:
            fichier_uploade = request.FILES.get(type_doc_code)
            if fichier_uploade:
                fichiers_soumis = True
                Document.objects.update_or_create(
                    eleve=eleve, type_document=type_doc_code,
                    defaults={'fichier': fichier_uploade}
                )
        
        # On met le statut en validation seulement si un fichier a été soumis
        if fichiers_soumis:
            eleve.statut_inscription = 'EN_VALIDATION'
        
        eleve.save() # On sauvegarde toutes les modifications (date + statut)
        
        messages.success(request, "Votre dossier a été mis à jour avec succès !")
        return redirect('dashboard_eleve')

    documents_soumis = eleve.documents.all()
    context = {
        'eleve': eleve, 'types_documents': Document.TYPE_CHOICES,
        'documents_soumis': documents_soumis,
    }
    return render(request, 'gestion_inscriptions/submit_documents.html', context)

# ==============================================================================
# VUES POUR LA MESSAGERIE (VERSION FINALE CORRIGÉE)
# ==============================================================================

# gestion_inscriptions/views.py

# gestion_inscriptions/views.py

@login_required
def boite_reception_vue(request):
    user = request.user
    
    # 1. Obtenir les conversations existantes
    sent_to_ids = Message.objects.filter(expediteur=user).values_list('destinataire_id', flat=True)
    received_from_ids = Message.objects.filter(destinataire=user).values_list('expediteur_id', flat=True)
    interlocuteur_ids = set(sent_to_ids) | set(received_from_ids)

    conversations = []
    if interlocuteur_ids:
        for user_id in interlocuteur_ids:
            latest_message = Message.objects.filter(
                (Q(expediteur=user, destinataire_id=user_id) | Q(expediteur_id=user_id, destinataire=user))
            ).latest('date_envoi')
            conversations.append(latest_message)
        conversations.sort(key=lambda m: m.date_envoi, reverse=True)

    # 2. Obtenir les contacts possibles pour démarrer une nouvelle conversation
    is_professeur = hasattr(user, 'classes_enseignees') and user.classes_enseignees.exists()
    contacts_potentiels = set()
    
    if is_professeur:
        # Un prof peut contacter ses élèves
        classes_enseignees = user.classes_enseignees.all()
        eleves_du_prof = Eleve.objects.filter(classe_postulee__in=classes_enseignees)
        contacts_potentiels.update(eleve.utilisateur for eleve in eleves_du_prof)
        # Et les autres professeurs
        autres_profs = User.objects.filter(classes_enseignees__isnull=False).exclude(id=user.id)
        contacts_potentiels.update(autres_profs)
    else: # Pour les élèves (et admins qui ne sont pas profs)
        try:
            eleve = user.eleve
            if eleve.classe_postulee:
                # Un élève peut contacter son prof principal
                if eleve.classe_postulee.professeur_principal:
                    contacts_potentiels.add(eleve.classe_postulee.professeur_principal)
                # Et ses camarades acceptés
                camarades = Eleve.objects.filter(
                    classe_postulee=eleve.classe_postulee, statut_inscription='ACCEPTE'
                ).exclude(utilisateur=user)
                contacts_potentiels.update(c.utilisateur for c in camarades)
        except Eleve.DoesNotExist:
            pass # L'utilisateur connecté est probablement un admin

    # Tout le monde peut contacter l'administration
    admins = User.objects.filter(is_superuser=True)
    contacts_potentiels.update(admins)
    
    # Un admin peut contacter tous les profs
    if user.is_superuser:
        tous_les_profs = User.objects.filter(classes_enseignees__isnull=False)
        contacts_potentiels.update(tous_les_profs)

    # On retire soi-même et les contacts avec qui une conversation existe déjà
    contacts_a_afficher = [c for c in contacts_potentiels if c.id not in interlocuteur_ids and c.id != user.id]
    
    # 3. Trier les contacts par rôle pour l'affichage
    contacts_admin = sorted([c for c in contacts_a_afficher if c.is_superuser], key=lambda u: u.get_full_name())
    contacts_professeurs = sorted([c for c in contacts_a_afficher if hasattr(c, 'classes_enseignees') and c.classes_enseignees.exists() and not c.is_superuser], key=lambda u: u.get_full_name())
    contacts_eleves = sorted([c for c in contacts_a_afficher if hasattr(c, 'eleve')], key=lambda u: u.get_full_name())
    
    context = {
        'conversations': conversations,
        'contacts_admin': contacts_admin,
        'contacts_professeurs': contacts_professeurs,
        'contacts_eleves': contacts_eleves,
        'is_professeur': is_professeur,
        'is_admin': user.is_superuser,
    }
    return render(request, 'gestion_inscriptions/boite_reception.html', context)
@login_required
def conversation_vue(request, interlocuteur_id):
    try:
        interlocuteur = User.objects.get(id=interlocuteur_id)
    except User.DoesNotExist:
        messages.error(request, "Utilisateur non trouvé.")
        return redirect('boite_reception')

    # Si la requête est un POST, on crée le message
    if request.method == 'POST':
        contenu = request.POST.get('contenu')
        if contenu:
            Message.objects.create(
                expediteur=request.user,
                destinataire=interlocuteur,
                contenu=contenu
            )
        # IMPORTANT : On ne redirige PAS ici. On laisse la vue continuer
        # pour qu'elle puisse récupérer le nouveau message et ré-afficher la page.

    # On récupère TOUS les messages de la conversation (y compris le nouveau si c'était un POST)
    messages_conversation = Message.objects.filter(
        (Q(expediteur=request.user) & Q(destinataire=interlocuteur)) |
        (Q(expediteur=interlocuteur) & Q(destinataire=request.user))
    ).order_by('date_envoi')

    # On marque les messages reçus comme "lus"
    messages_conversation.filter(destinataire=request.user).update(lu=True)
    
    # On détermine le rôle pour le template de base
    is_professeur = hasattr(request.user, 'classes_enseignees') and request.user.classes_enseignees.exists()
    
    context = {
        'interlocuteur': interlocuteur,
        'messages_conversation': messages_conversation,
        'is_professeur': is_professeur,
        'is_admin': request.user.is_superuser,
    }
    return render(request, 'gestion_inscriptions/conversation.html', context)
# ==============================================================================
# ✅ VUE API POUR LE FILTRAGE DYNAMIQUE
# ==============================================================================
def api_get_classes_par_campus(request):
    campus_id = request.GET.get('campus_id')
    if not campus_id:
        return JsonResponse({'classes': []})
        
    classes = Classe.objects.filter(campus_id=campus_id).values('id', 'nom')
    return JsonResponse({'classes': list(classes)})
@login_required
def exclure_eleve_vue(request, eleve_id):
    # Sécurité : Seuls les superusers peuvent accéder à cette vue
    if not request.user.is_superuser:
        messages.error(request, "Action non autorisée.")
        return redirect('connexion') # ou une page d'accueil appropriée

    try:
        eleve_a_exclure = Eleve.objects.get(id=eleve_id)
    except Eleve.DoesNotExist:
        messages.error(request, "L'élève n'existe pas.")
        return redirect('dashboard_admin')

    # On change le statut de l'élève
    eleve_a_exclure.statut_inscription = 'EXCLU'
    eleve_a_exclure.save()

    # On désactive le compte utilisateur associé
    utilisateur = eleve_a_exclure.utilisateur
    utilisateur.is_active = False
    utilisateur.save()

    messages.success(request, f"L'élève {eleve_a_exclure.prenom} {eleve_a_exclure.nom} a été exclu et son compte désactivé.")
    return redirect('dashboard_admin')
# ==============================================================================
# ✅ NOUVELLE VUE POUR L'EXPORT EXCEL
# ==============================================================================

@login_required
def export_eleves_excel_vue(request):
    """
    Génère un fichier Excel contenant la liste des élèves acceptés
    d'un professeur, triée par ordre alphabétique.
    """
    # Sécurité : On vérifie que l'utilisateur est bien un professeur
    is_professeur = hasattr(request.user, 'classes_enseignees') and request.user.classes_enseignees.exists()
    if not is_professeur:
        messages.error(request, "Accès non autorisé.")
        return redirect('connexion')

    # Créer une réponse HTTP de type fichier Excel
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    # Nommer le fichier qui sera téléchargé
    response['Content-Disposition'] = 'attachment; filename="liste_eleves.xlsx"'

    # Créer un classeur et une feuille Excel en mémoire
    workbook = openpyxl.Workbook()
    worksheet = workbook.active
    worksheet.title = 'Liste des Élèves'

    # Définir les en-têtes des colonnes
    columns = ['Nom', 'Prénom', 'Date de Naissance', 'Classe']
    for col_num, column_title in enumerate(columns, 1):
        cell = worksheet.cell(row=1, column=col_num)
        cell.value = column_title
        cell.font = openpyxl.styles.Font(bold=True)
        worksheet.column_dimensions[get_column_letter(col_num)].width = 25

    # Récupérer les élèves du professeur
    classes_enseignees = request.user.classes_enseignees.all()
    eleves = Eleve.objects.filter(
        classe_postulee__in=classes_enseignees,
        statut_inscription='ACCEPTE'
    ).order_by('nom', 'prenom')

    # Remplir les lignes avec les données des élèves
    row_num = 2
    for eleve in eleves:
        worksheet.cell(row=row_num, column=1).value = eleve.nom
        worksheet.cell(row=row_num, column=2).value = eleve.prenom
        
        # Formater la date pour l'export, ou mettre 'N/A' si elle n'existe pas
        date_naissance_formatee = eleve.date_naissance.strftime('%d/%m/%Y') if eleve.date_naissance else 'Non renseignée'
        worksheet.cell(row=row_num, column=3).value = date_naissance_formatee
        
        worksheet.cell(row=row_num, column=4).value = f"{eleve.classe_postulee.nom} ({eleve.campus.nom})"
        row_num += 1

    # Sauvegarder le classeur dans la réponse HTTP
    workbook.save(response)

    return response