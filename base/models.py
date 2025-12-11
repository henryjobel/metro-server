from django.db import models

class ContactMessage(models.Model):
    name = models.CharField(max_length=100, null=True,blank=True)
    subject = models.CharField(max_length=200, null=True,blank=True)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Message from {self.name} - {self.subject}"

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Contact Message'
        verbose_name_plural = 'Contact Messages'