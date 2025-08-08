# gestion_inscriptions/admin.py

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import Campus, Classe, Eleve, Document, Message, ProfilUtilisateur

# Permet d'éditer le Profil (et donc le campus) directement dans la page User de l'admin
class ProfilUtilisateurInline(admin.StackedInline):
    model = ProfilUtilisateur
    can_delete = False
    verbose_name_plural = 'Profils'

class UserAdmin(BaseUserAdmin):
    inlines = (ProfilUtilisateurInline,)

# On remplace l'admin User de base par le nôtre
admin.site.unregister(User)
admin.site.register(User, UserAdmin)

@admin.register(Campus)
class CampusAdmin(admin.ModelAdmin):
    list_display = ('nom', 'adresse')

@admin.register(Classe)
class ClasseAdmin(admin.ModelAdmin):
    list_display = ('nom', 'niveau', 'campus', 'capacite')
    list_filter = ('campus', 'niveau',)
    search_fields = ('nom',)

class DocumentInline(admin.TabularInline):
    model = Document
    extra = 1
    readonly_fields = ('date_upload',)

@admin.register(Eleve)
class EleveAdmin(admin.ModelAdmin):
    list_display = ('prenom', 'nom', 'campus', 'classe_postulee', 'statut_inscription', 'type_eleve')
    list_filter = ('campus', 'classe_postulee', 'statut_inscription', 'type_eleve')
    search_fields = ('nom', 'prenom', 'utilisateur__email')
    list_editable = ('statut_inscription',)
    ordering = ('nom', 'prenom')
    inlines = [DocumentInline]

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('expediteur', 'destinataire', 'date_envoi', 'lu')
    list_filter = ('lu', 'date_envoi')
    search_fields = ('contenu', 'expediteur__username', 'destinataire__username')