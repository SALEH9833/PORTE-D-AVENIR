# gestion_inscriptions/models.py

from django.db import models
from django.contrib.auth.models import User

# ==============================================================================
# MODÈLE POUR LES CAMPUS
# ==============================================================================
class Campus(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    adresse = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return self.nom

# ==============================================================================
# MODÈLE POUR LES CLASSES
# ==============================================================================
class Classe(models.Model):
    nom = models.CharField(max_length=100)
    niveau = models.CharField(max_length=50, help_text="Ex: Collège, Lycée")
    capacite = models.PositiveIntegerField(default=30)
    campus = models.ForeignKey(Campus, on_delete=models.CASCADE, related_name='classes')
    professeur_principal = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='classes_enseignees'
    )

    class Meta:
        unique_together = ('nom', 'campus')

    def __str__(self):
        return f"{self.nom} ({self.campus.nom})"

# ==============================================================================
# MODÈLE POUR LES PROFILS UTILISATEUR (lier un prof/admin à un campus)
# ==============================================================================
class ProfilUtilisateur(models.Model):
    utilisateur = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profil')
    campus = models.ForeignKey(Campus, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.utilisateur.username

# ==============================================================================
# MODÈLE POUR LES ÉLÈVES
# ==============================================================================
class Eleve(models.Model):
    TYPE_CHOICES = [
        ('NOUVEAU', 'Nouveau Candidat'),
        ('ANCIEN', 'Ancien Élève'),
    ]
    STATUT_CHOICES = [
        ('EN_ATTENTE', 'En attente de documents'),
        ('EN_VALIDATION', 'Dossier en validation'),
        ('ACCEPTE', 'Accepté'),
        ('REFUSE', 'Refusé'),
        ('EXCLU', 'Exclu')
    ]

    utilisateur = models.OneToOneField(User, on_delete=models.CASCADE, related_name='eleve')
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    date_naissance = models.DateField(null=True, blank=True)
    type_eleve = models.CharField(max_length=10, choices=TYPE_CHOICES, default='NOUVEAU')
    classe_postulee = models.ForeignKey(Classe, on_delete=models.PROTECT, null=True, related_name='eleves')
    campus = models.ForeignKey(Campus, on_delete=models.PROTECT, related_name='eleves')
    statut_inscription = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default='EN_ATTENTE'
    )

    def __str__(self):
        return f"{self.prenom} {self.nom} ({self.campus.nom})"

# ==============================================================================
# MODÈLE POUR LES DOCUMENTS (Inchangé)
# ==============================================================================
class Document(models.Model):
    eleve = models.ForeignKey(Eleve, on_delete=models.CASCADE, related_name='documents')
    TYPE_CHOICES = [
        ('PHOTO', 'Photo d\'identité'),
        ('BULLETIN_1', 'Bulletin du 1er Trimestre'),
        ('BULLETIN_2', 'Bulletin du 2ème Trimestre'),
        ('BULLETIN_3', 'Bulletin du 3ème Trimestre'),
        ('ACTE_NAISSANCE', 'Acte de Naissance'),
        ('CARTE_ELEVE', 'Ancienne Carte d\'élève'),
    ]
    type_document = models.CharField(max_length=20, choices=TYPE_CHOICES)
    fichier = models.FileField(upload_to='documents_eleves/')
    date_upload = models.DateTimeField(auto_now_add=True)
    class Meta:
        unique_together = ('eleve', 'type_document')
    def __str__(self):
        return f"{self.get_type_document_display()} pour {self.eleve}"

# ==============================================================================
# MODÈLE POUR LA MESSAGERIE (Inchangé)
# ==============================================================================
class Message(models.Model):
    expediteur = models.ForeignKey(User, on_delete=models.CASCADE, related_name='messages_envoyes')
    destinataire = models.ForeignKey(User, on_delete=models.CASCADE, related_name='messages_recus')
    contenu = models.TextField()
    date_envoi = models.DateTimeField(auto_now_add=True)
    lu = models.BooleanField(default=False)
    class Meta:
        ordering = ['date_envoi']
    def __str__(self):
        return f"De {self.expediteur} à {self.destinataire}"