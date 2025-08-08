# gestion_inscriptions/urls.py

from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
urlpatterns = [
    # URLs Générales
    path('', views.vue_connexion, name='connexion'),
    path('inscription/', views.vue_inscription, name='inscription'),
    path('deconnexion/', views.deconnexion_vue, name='deconnexion'),
    
    # URLs Élève
    path('tableau-de-bord/', views.tableau_de_bord_eleve, name='dashboard_eleve'),
    path('soumettre-documents/', views.soumission_documents_vue, name='soumettre_documents'),
    
    # URLs Professeur
    path('professeur/dashboard/', views.dashboard_professeur_vue, name='dashboard_professeur'),
    path('professeur/eleves/', views.prof_students_list_vue, name='prof_students_list'),
    path('professeur/classes/', views.prof_classes_list_vue, name='prof_classes_list'),
    
    # URLs Admin
    path('administration/', views.tableau_de_bord_admin_vue, name='dashboard_admin'),
    
    # URLs Messagerie (partagées)
    path('messagerie/', views.boite_reception_vue, name='boite_reception'),
    path('messagerie/<int:interlocuteur_id>/', views.conversation_vue, name='conversation'),
     path('api/classes/', views.api_get_classes_par_campus, name='api_get_classes'),
     path('eleve/<int:eleve_id>/exclure/', views.exclure_eleve_vue, name='exclure_eleve'),
     path('professeur/eleves/export/', views.export_eleves_excel_vue, name='export_eleves_excel'),
      path('password_reset/', 
         auth_views.PasswordResetView.as_view(
             template_name="registration/password_reset_form.html" # Nouveau chemin
         ), 
         name='password_reset'),
         
    path('password_reset/done/', 
         auth_views.PasswordResetDoneView.as_view(
             template_name="registration/password_reset_done.html" # Nouveau chemin
         ), 
         name='password_reset_done'),
         
    path('reset/<uidb64>/<token>/', 
         auth_views.PasswordResetConfirmView.as_view(
             template_name="registration/password_reset_confirm.html" # Nouveau chemin
         ), 
         name='password_reset_confirm'),
         
    path('reset/done/', 
         auth_views.PasswordResetCompleteView.as_view(
             template_name="registration/password_reset_complete.html" # Nouveau chemin
         ), 
         name='password_reset_complete'),
]