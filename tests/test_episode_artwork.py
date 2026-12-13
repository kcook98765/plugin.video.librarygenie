"""Regression checks for the native episode presentation inputs."""
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock, patch


class EpisodeArtworkTest(unittest.TestCase):
    def setUp(self):
        tag = Mock()
        self.item = Mock()
        self.item.getVideoInfoTag.return_value = tag
        self.tag = tag
        kodi = types.SimpleNamespace(LOGDEBUG=0, LOGINFO=1, LOGWARNING=2, LOGERROR=4,
                                     log=lambda *a: None, getInfoLabel=lambda label: '21.3')
        gui = types.SimpleNamespace(ListItem=Mock(return_value=self.item))
        modules = {'xbmc': kodi, 'xbmcgui': gui, 'xbmcplugin': types.SimpleNamespace()}
        # Test the item builders without loading unrelated Kodi window modules.
        ui = types.ModuleType("lib.ui")
        ui.__path__ = [str(Path(__file__).resolve().parents[1] / "lib" / "ui")]
        modules["lib.ui"] = ui
        self.addCleanup(patch.stopall)
        patch.dict(sys.modules, modules).start()
        from lib.ui.listitem_builder import ListItemBuilder
        from lib.utils.listitem_utils import ListItemArtManager, ListItemMetadataManager
        self.art_manager = ListItemArtManager('test')
        self.builder = object.__new__(ListItemBuilder)
        self.builder.art_manager = self.art_manager
        self.builder.metadata_manager = ListItemMetadataManager('test')
        self.builder.logger = Mock()
        self.builder.addon_id = 'test'
        self.parent = {
            'thumb': '/episode.png', 'season.landscape': '/season.png',
            'tvshow.landscape': '/show-wide.png', 'tvshow.fanart': '/show-fan.png',
            'tvshow.poster': '/show-poster.png',
        }

    def test_saved_list_sets_native_episode_type_and_watched_state(self):
        for count in (0, 1):
            with self.subTest(count=count):
                self.builder.build_media_listitem({
                    'title': 'An episode', 'media_type': 'episode', 'playcount': count,
                    'art': json.dumps(self.parent), 'kodi_id': 5,
                })
                self.tag.setMediaType.assert_called_with('episode')
                self.tag.setPlaycount.assert_called_with(count)
                self.item.setArt.assert_called_with(dict(self.parent, fanart='/show-fan.png'))

    def test_library_row_preserves_native_parent_art(self):
        row = self.builder._create_library_listitem({
            'title': 'An episode', 'media_type': 'episode', 'playcount': 0,
            'art': self.parent, 'kodi_id': 5, 'file_path': '/episode.mkv',
        })
        self.assertIsNotNone(row)
        self.tag.setMediaType.assert_called_with('episode')
        self.tag.setPlaycount.assert_called_with(0)
        self.item.setArt.assert_called_with(dict(self.parent, fanart='/show-fan.png'))

    def test_existing_episode_fanart_wins_and_input_is_not_modified(self):
        item = dict(self.parent, fanart='/episode-fan.png')
        output = self.art_manager.build_art_dict({'media_type': 'episode', 'art': item})
        self.assertEqual(output, item)
        self.assertIsNot(output, item)

    def test_unrelated_movies_do_not_receive_parent_art(self):
        output = self.art_manager.build_art_dict({'media_type': 'movie', 'art': self.parent})
        self.assertEqual(output, {'thumb': '/episode.png'})
