from io import StringIO
from unittest.mock import MagicMock, patch

from django.contrib.contenttypes.models import ContentType
from django.contrib.sites.models import Site
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase

from postgres_searchindex.management import indexing
from postgres_searchindex.models import IndexEntry


class UpdateCommandTests(SimpleTestCase):
    def setUp(self):
        self.sources = {}
        for model in (ContentType, Site, IndexEntry):
            source = MagicMock(model=model)
            source.return_value.model = model
            source.return_value.get_queryset.return_value.count.return_value = 0
            self.sources[model] = source

    @patch.object(IndexEntry.objects, "filter")
    @patch.object(ContentType.objects, "get_for_model")
    @patch.object(indexing.conf, "POSTGRES_SEARCHINDEX", {"default": {}})
    def run_update(self, labels, content_type, index_filter):
        with patch.object(
            indexing.source_pool, "get_sources", return_value=self.sources
        ):
            call_command("postgres_searchindex_update", *labels, stdout=StringIO())
            self.assertEqual(index_filter.call_count, content_type.call_count)
            return [call.args[0] for call in content_type.call_args_list]

    def test_no_labels_updates_all_sources(self):
        self.assertEqual(self.run_update([]), list(self.sources))

    def test_only_selected_sources_are_indexed_and_cleaned_up(self):
        models = self.run_update(["sites.Site", "contenttypes", "sites.site"])
        self.assertEqual(models, [ContentType, Site])
        self.sources[Site].assert_called_once()
        self.sources[ContentType].assert_called_once()
        self.sources[IndexEntry].assert_not_called()

    def test_invalid_label_fails_before_indexing(self):
        with self.assertRaisesMessage(
            CommandError, "No registered index source for: sites.missing"
        ):
            self.run_update(["sites", "sites.missing"])
        self.sources[Site].assert_not_called()
