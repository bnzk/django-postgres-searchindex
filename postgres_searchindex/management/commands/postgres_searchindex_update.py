from django.core.management import BaseCommand

from postgres_searchindex.management.indexing import update_index


class Command(BaseCommand):
    help = "update index"

    def add_arguments(self, parser):
        parser.add_argument(
            "labels",
            nargs="*",
            metavar="app_label[.ModelName]",
            help="Only update registered sources for these apps or models.",
        )

    def handle(self, *args, **options):
        update_index(self.stdout, options["labels"])
