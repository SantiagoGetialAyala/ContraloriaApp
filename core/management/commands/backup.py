import os
import sqlite3
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone


def podar_copias(folder, conservar):
    """Borra las copias más antiguas y deja las `conservar` más recientes (0 = no borra ninguna)."""
    if conservar <= 0:
        return []
    copias = sorted(folder.glob('talento-*.sqlite3'))
    viejas = copias[:-conservar]
    for vieja in viejas:
        vieja.unlink()
    return viejas


class Command(BaseCommand):
    help = 'Crea una copia SQLite consistente, incluidos documentos y auditoría, en <datos>/backups.'

    def add_arguments(self, parser):
        parser.add_argument('--conservar', type=int, default=0,
                            help='Conserva solo las N copias más recientes (0 = no borrar ninguna).')

    def handle(self, *args, conservar=0, **options):
        folder = settings.DATA_DIR / 'backups'
        folder.mkdir(mode=0o700, exist_ok=True)
        destination = folder / ('talento-' + timezone.now().strftime('%Y%m%d-%H%M%S-%f') + '.sqlite3')
        fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
        # La API de copia de SQLite produce un archivo consistente aunque la aplicación esté en uso.
        with sqlite3.connect(settings.DATABASES['default']['NAME']) as source, sqlite3.connect(destination) as target:
            source.backup(target)
        self.stdout.write(self.style.SUCCESS(f'Copia consistente creada: {destination}'))
        for vieja in podar_copias(folder, conservar):
            self.stdout.write(f'Copia antigua eliminada: {vieja.name}')
