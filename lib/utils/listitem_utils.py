#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
LibraryGenie - ListItem Utilities
Consolidated utilities for Kodi ListItem operations to eliminate code duplication
"""

import xbmcgui
from typing import Dict, Any, Optional, List, Tuple, Callable
from lib.utils.kodi_version import get_kodi_major_version
from lib.utils.kodi_log import get_kodi_logger

logger = get_kodi_logger('lib.utils.listitem_utils')

class ListItemMetadataManager:
    """Unified metadata manager for Kodi ListItems with version-aware handling"""
    
    def __init__(self, addon_id: str):
        self.addon_id = addon_id
        self.logger = logger
        
    def set_basic_metadata(self, list_item: xbmcgui.ListItem, title: str, plot: Optional[str] = None, item_type: str = "video") -> bool:
        """
        Set basic metadata (title and plot) using version-appropriate method.
        
        Args:
            list_item: The ListItem to set metadata on
            title: The title to set
            plot: Optional plot/description text
            item_type: Used for logging context (e.g., "list", "folder", "movie")
            
        Returns:
            bool: True if metadata was set successfully, False otherwise
        """
        try:
            kodi_major = get_kodi_major_version()
            
            if kodi_major >= 21:
                # v21+: Use InfoTagVideo ONLY - avoid setInfo() to prevent deprecation warnings
                return self._set_metadata_infotag(list_item, title, plot, item_type, allow_fallback=False)
                
            elif kodi_major == 20:
                # v20: Try InfoTagVideo first, fallback to setInfo() if needed
                return self._set_metadata_infotag(list_item, title, plot, item_type, allow_fallback=True)
                
            else:
                # v19: Use setInfo() only
                return self._set_metadata_setinfo(list_item, title, plot, item_type)
                
        except Exception as e:
            self.logger.error("METADATA: Failed to set basic metadata for %s '%s': %s", item_type, title, e)
            return False
    
    def _set_metadata_infotag(self, list_item: xbmcgui.ListItem, title: str, plot: Optional[str] = None, item_type: str = "video", allow_fallback: bool = True) -> bool:
        """Set metadata using InfoTagVideo method"""
        try:
            video_info_tag = list_item.getVideoInfoTag()
            
            # Set basic media type if this is a video item
            if item_type in ["movie", "episode", "tvshow", "video"]:
                video_info_tag.setMediaType(item_type if item_type != "video" else "movie")
            
            video_info_tag.setTitle(title)
            if plot:
                video_info_tag.setPlot(plot)
            
            kodi_major = get_kodi_major_version()
            self.logger.debug("METADATA v%d+: Set metadata via InfoTagVideo for %s '%s'", kodi_major, item_type, title)
            return True
            
        except Exception as e:
            kodi_major = get_kodi_major_version()
            if allow_fallback and kodi_major == 20:
                self.logger.warning("METADATA v20: InfoTagVideo failed for %s '%s': %s, falling back to setInfo()", item_type, title, e)
                return self._set_metadata_setinfo(list_item, title, plot, item_type)
            else:
                self.logger.error("METADATA v%d+: InfoTagVideo failed for %s '%s': %s", kodi_major, item_type, title, e)
                return False
    
    def _set_metadata_setinfo(self, list_item: xbmcgui.ListItem, title: str, plot: Optional[str] = None, item_type: str = "video") -> bool:
        """Set metadata using setInfo method"""
        try:
            info_dict = {'title': title}
            if plot:
                info_dict['plot'] = plot
                
            list_item.setInfo('video', info_dict)
            self.logger.debug("METADATA v19: Set metadata via setInfo for %s '%s'", item_type, title)
            return True
            
        except Exception as e:
            self.logger.error("METADATA v19: setInfo failed for %s '%s': %s", item_type, title, e)
            return False
    
    def set_comprehensive_metadata(self, list_item: xbmcgui.ListItem, item_data: Dict[str, Any], title_override: Optional[str] = None) -> bool:
        """
        Set comprehensive metadata for media items using version-appropriate method.
        
        Args:
            list_item: The ListItem to set metadata on
            item_data: Dictionary containing item metadata
            title_override: Optional title override (useful for formatted episode titles)
            
        Returns:
            bool: True if metadata was set successfully
        """
        try:
            kodi_major = get_kodi_major_version()
            title = title_override or item_data.get('title', 'Unknown')
            
            if kodi_major >= 20:
                # v20+: Use InfoTagVideo setters
                return self._set_comprehensive_infotag(list_item, item_data, title)
            else:
                # v19: Use setInfo() with lightweight info dict
                return self._set_comprehensive_setinfo(list_item, item_data, title)
                
        except Exception as e:
            self.logger.error("METADATA: Failed to set comprehensive metadata: %s", e)
            return False
    
    def _set_comprehensive_infotag(self, list_item: xbmcgui.ListItem, item_data: Dict[str, Any], title: str) -> bool:
        """Set comprehensive metadata using InfoTagVideo"""
        import json
        try:
            video_info_tag = list_item.getVideoInfoTag()
            
            # CRITICAL: Set media type FIRST - required for proper metadata display in v20+
            media_type = item_data.get('media_type', 'movie')
            video_info_tag.setMediaType(media_type)
            
            # Core fields
            video_info_tag.setTitle(title)
            
            if item_data.get('originaltitle') and item_data['originaltitle'] != item_data.get('title'):
                video_info_tag.setOriginalTitle(item_data['originaltitle'])
            
            if item_data.get('plot'):
                video_info_tag.setPlot(item_data['plot'])
            
            if item_data.get('year'):
                try:
                    video_info_tag.setYear(int(item_data['year']))
                except (ValueError, TypeError):
                    pass
            
            if item_data.get('rating'):
                try:
                    video_info_tag.setRating(float(item_data['rating']))
                except (ValueError, TypeError):
                    pass
            
            if item_data.get('genre'):
                try:
                    # Handle different genre formats
                    if isinstance(item_data['genre'], list):
                        # Already a list
                        video_info_tag.setGenres(item_data['genre'])
                    elif isinstance(item_data['genre'], str):
                        if item_data['genre'].lstrip().startswith('['):
                            # JSON array string - parse it
                            genre_list = json.loads(item_data['genre'])
                            video_info_tag.setGenres(genre_list if isinstance(genre_list, list) else [item_data['genre']])
                        else:
                            # Comma-separated string - split it
                            genre_list = [g.strip() for g in item_data['genre'].split(',') if g.strip()]
                            video_info_tag.setGenres(genre_list)
                    else:
                        # Unknown format - convert to list
                        video_info_tag.setGenres([str(item_data['genre'])])
                except (json.JSONDecodeError, ValueError) as e:
                    # Fallback for malformed data
                    self.logger.warning("METADATA: Failed to parse genre '%s': %s", item_data.get('genre'), e)
                    video_info_tag.setGenres([str(item_data['genre'])])
            
            if item_data.get('votes'):
                try:
                    video_info_tag.setVotes(int(item_data['votes']))
                except (ValueError, TypeError):
                    pass
                    
            # Handle duration - prefer duration_seconds if available, else convert from minutes
            if item_data.get('duration_seconds'):
                try:
                    video_info_tag.setDuration(int(item_data['duration_seconds']))
                except (ValueError, TypeError):
                    pass
            elif item_data.get('duration'):
                try:
                    # Duration is stored in minutes, but InfoTagVideo.setDuration expects seconds
                    duration_minutes = int(item_data['duration'])
                    duration_seconds = duration_minutes * 60
                    video_info_tag.setDuration(duration_seconds)
                except (ValueError, TypeError):
                    pass
                    
            if item_data.get('mpaa'):
                video_info_tag.setMpaa(item_data['mpaa'])
                
            if item_data.get('director'):
                try:
                    # V20+ stores director as JSON array, parse it back to list
                    if isinstance(item_data['director'], str) and item_data['director'].startswith('['):
                        director_list = json.loads(item_data['director'])
                        video_info_tag.setDirectors(director_list if isinstance(director_list, list) else [item_data['director']])
                    else:
                        # Handle as string or already parsed list
                        video_info_tag.setDirectors([item_data['director']] if isinstance(item_data['director'], str) else item_data['director'])
                except (json.JSONDecodeError, ValueError):
                    # Fallback for malformed JSON or non-JSON strings
                    video_info_tag.setDirectors([item_data['director']] if isinstance(item_data['director'], str) else item_data['director'])
                
            if item_data.get('studio'):
                try:
                    # Handle different studio formats
                    if isinstance(item_data['studio'], list):
                        # Already a list
                        video_info_tag.setStudios(item_data['studio'])
                    elif isinstance(item_data['studio'], str):
                        if item_data['studio'].lstrip().startswith('['):
                            # JSON array string - parse it
                            studio_list = json.loads(item_data['studio'])
                            video_info_tag.setStudios(studio_list if isinstance(studio_list, list) else [item_data['studio']])
                        else:
                            # Comma-separated string - split it
                            studio_list = [s.strip() for s in item_data['studio'].split(',') if s.strip()]
                            video_info_tag.setStudios(studio_list)
                    else:
                        # Unknown format - convert to list
                        video_info_tag.setStudios([str(item_data['studio'])])
                except (json.JSONDecodeError, ValueError) as e:
                    # Fallback for malformed data
                    self.logger.warning("METADATA: Failed to parse studio '%s': %s", item_data.get('studio'), e)
                    video_info_tag.setStudios([str(item_data['studio'])])
                
            if item_data.get('country'):
                video_info_tag.setCountries([item_data['country']] if isinstance(item_data['country'], str) else item_data['country'])
                
            if item_data.get('writer'):
                video_info_tag.setWriters([item_data['writer']] if isinstance(item_data['writer'], str) else item_data['writer'])
                
            if item_data.get('imdbnumber'):
                video_info_tag.setIMDbNumber(item_data['imdbnumber'])
                
            # setUniqueId introduced in Kodi v20+, but double-check it exists
            if item_data.get('tmdb_id') and get_kodi_major_version() >= 20 and hasattr(video_info_tag, 'setUniqueId'):
                video_info_tag.setUniqueId(str(item_data['tmdb_id']), 'tmdb')
            
            # Common fields for movies and episodes
            if item_data.get('premiered'):
                video_info_tag.setPremiered(item_data['premiered'])
            if item_data.get('playcount') is not None:
                video_info_tag.setPlaycount(int(item_data['playcount']))
            if item_data.get('lastplayed'):
                video_info_tag.setLastPlayed(item_data['lastplayed'])
            
            # Date added field for SORT_METHOD_DATEADDED support
            if item_data.get('date_added'):
                video_info_tag.setDateAdded(item_data['date_added'])
            
            # Episode-specific fields
            if item_data.get('media_type') == 'episode':
                if item_data.get('tvshowtitle'):
                    video_info_tag.setTvShowTitle(item_data['tvshowtitle'])
                if item_data.get('season') is not None:
                    video_info_tag.setSeason(int(item_data['season']))
                if item_data.get('episode') is not None:
                    video_info_tag.setEpisode(int(item_data['episode']))
                if item_data.get('aired'):
                    video_info_tag.setFirstAired(item_data['aired'])
            
            return True
            
        except Exception as e:
            self.logger.error("METADATA: InfoTagVideo comprehensive setup failed for '%s': %s", title, e)
            return False
    
    def _set_comprehensive_setinfo(self, list_item: xbmcgui.ListItem, item_data: Dict[str, Any], title: str) -> bool:
        """Set comprehensive metadata using setInfo"""
        import json
        try:
            info = {'title': title}
            
            # Add available fields
            if item_data.get('originaltitle') and item_data['originaltitle'] != item_data.get('title'):
                info['originaltitle'] = item_data['originaltitle']
            
            if item_data.get('sorttitle'):
                info['sorttitle'] = item_data['sorttitle']
                
            if item_data.get('premiered'):
                info['premiered'] = item_data['premiered']
            
            if item_data.get('plot'):
                info['plot'] = item_data['plot']
            
            # Common fields for movies and episodes
            if item_data.get('playcount') is not None:
                info['playcount'] = str(int(item_data['playcount']))
            if item_data.get('lastplayed'):
                info['lastplayed'] = item_data['lastplayed']
            
            # Date added field for SORT_METHOD_DATEADDED support
            if item_data.get('date_added'):
                info['dateadded'] = item_data['date_added']
            
            if item_data.get('year'):
                try:
                    info['year'] = str(int(item_data['year']))
                except (ValueError, TypeError):
                    pass
            
            if item_data.get('rating'):
                try:
                    info['rating'] = str(float(item_data['rating']))
                except (ValueError, TypeError):
                    pass
            
            if item_data.get('genre'):
                try:
                    # Handle different genre formats for V19 setInfo compatibility
                    if isinstance(item_data['genre'], list):
                        # Already a Python list - join to comma-separated string
                        info['genre'] = ', '.join(item_data['genre'])
                    elif isinstance(item_data['genre'], str) and item_data['genre'].lstrip().startswith('['):
                        # V20+ JSON-formatted genre data - parse and join
                        genre_list = json.loads(item_data['genre'])
                        info['genre'] = ', '.join(genre_list) if isinstance(genre_list, list) else item_data['genre']
                    else:
                        # Handle as regular string
                        info['genre'] = str(item_data['genre'])
                except (json.JSONDecodeError, ValueError):
                    # Fallback for malformed JSON - ensure string conversion
                    info['genre'] = str(item_data['genre'])
            
            if item_data.get('votes'):
                try:
                    info['votes'] = str(int(item_data['votes']))
                except (ValueError, TypeError):
                    pass
                    
            # Handle duration - prefer duration_seconds if available, else convert from minutes
            if item_data.get('duration_seconds'):
                try:
                    info['duration'] = str(int(item_data['duration_seconds']))
                except (ValueError, TypeError):
                    pass
            elif item_data.get('duration'):
                try:
                    # Duration is stored in minutes, but V19 needs seconds
                    duration_minutes = int(item_data['duration'])
                    duration_seconds = duration_minutes * 60
                    info['duration'] = str(duration_seconds)
                except (ValueError, TypeError):
                    pass
                    
            if item_data.get('mpaa'):
                info['mpaa'] = item_data['mpaa']
                
            if item_data.get('director'):
                try:
                    # Handle different director formats for V19 setInfo compatibility
                    if isinstance(item_data['director'], list):
                        # Already a Python list - join to comma-separated string
                        info['director'] = ', '.join(item_data['director'])
                    elif isinstance(item_data['director'], str) and item_data['director'].lstrip().startswith('['):
                        # V20+ JSON-formatted director data - parse and join
                        director_list = json.loads(item_data['director'])
                        info['director'] = ', '.join(director_list) if isinstance(director_list, list) else item_data['director']
                    else:
                        # Handle as regular string
                        info['director'] = str(item_data['director'])
                except (json.JSONDecodeError, ValueError):
                    # Fallback for malformed JSON - ensure string conversion
                    info['director'] = str(item_data['director'])
                
            if item_data.get('studio'):
                info['studio'] = item_data['studio']
                
            if item_data.get('country'):
                info['country'] = item_data['country']
                
            if item_data.get('writer'):
                info['writer'] = item_data['writer']
                
            if item_data.get('imdbnumber'):
                info['imdbnumber'] = item_data['imdbnumber']
                
            # V19 Note: Don't set tmdb in setInfo() - not supported as video info key in v19
            # TMDb IDs are properly handled in v20+ via setUniqueId() method (line 209)
            # if item_data.get('tmdb_id'):
            #     info['tmdb'] = str(item_data['tmdb_id'])
            
            # Episode-specific fields
            if item_data.get('media_type') == 'episode':
                if item_data.get('tvshowtitle'):
                    info['tvshowtitle'] = item_data['tvshowtitle']
                if item_data.get('season') is not None:
                    info['season'] = str(int(item_data['season']))
                if item_data.get('episode') is not None:
                    info['episode'] = str(int(item_data['episode']))
                if item_data.get('aired'):
                    info['aired'] = item_data['aired']
            
            info['mediatype'] = item_data.get('media_type', 'movie')
            
            list_item.setInfo('video', info)
            return True
            
        except Exception as e:
            self.logger.error("METADATA: setInfo comprehensive setup failed for '%s': %s", title, e)
            return False

class ListItemPropertyManager:
    """Unified property manager for Kodi ListItems"""
    
    def __init__(self):
        self.logger = logger
    
    def set_standard_properties(self, list_item: xbmcgui.ListItem, 
                              is_playable: bool = False,
                              media_type: Optional[str] = None,
                              db_id: Optional[int] = None,
                              **extra_properties) -> bool:
        """
        Set standard properties that are commonly used across different ListItem types.
        
        Args:
            list_item: The ListItem to set properties on
            is_playable: Whether the item is playable
            media_type: Media type (movie, episode, etc.)
            db_id: Database ID for library items
            **extra_properties: Additional properties to set
            
        Returns:
            bool: True if properties were set successfully
        """
        try:
            # Set IsPlayable property
            list_item.setProperty('IsPlayable', 'true' if is_playable else 'false')
            
            # Set media type properties if provided
            if media_type:
                list_item.setProperty('mediatype', media_type)
                list_item.setProperty('dbtype', media_type)
            
            # Set database ID if provided
            if db_id is not None:
                list_item.setProperty('dbid', str(db_id))
            
            # Set any extra properties
            for key, value in extra_properties.items():
                if value is not None:
                    list_item.setProperty(key, str(value))
            
            self.logger.debug("PROPERTIES: Set standard properties (playable=%s, media_type=%s, db_id=%s)", 
                            is_playable, media_type, db_id)
            return True
            
        except Exception as e:
            self.logger.error("PROPERTIES: Failed to set standard properties: %s", e)
            return False

class ListItemArtManager:
    """Unified art manager for Kodi ListItems"""
    
    def __init__(self, addon_id: str):
        self.addon_id = addon_id
        self.logger = logger
    
    def apply_art(self, list_item: xbmcgui.ListItem, art_dict: Optional[Dict[str, str]] = None, 
                  fallback_icon: str = 'DefaultFolder.png') -> bool:
        """
        Apply artwork to a ListItem with fallback handling.
        
        Args:
            list_item: The ListItem to apply art to
            art_dict: Dictionary of art to apply
            fallback_icon: Fallback icon to use if art fails
            
        Returns:
            bool: True if art was applied successfully
        """
        try:
            if art_dict:
                list_item.setArt(art_dict)
                self.logger.debug("ART: Applied custom art with %d items", len(art_dict))
                return True
            else:
                # Apply fallback art
                return self._apply_fallback_art(list_item, fallback_icon)
                
        except Exception as e:
            self.logger.error("ART: Failed to apply custom art: %s", e)
            return self._apply_fallback_art(list_item, fallback_icon)
    
    def _apply_fallback_art(self, list_item: xbmcgui.ListItem, fallback_icon: str) -> bool:
        """Apply fallback art when custom art fails"""
        try:
            list_item.setArt({
                'icon': fallback_icon,
                'thumb': fallback_icon
            })
            self.logger.debug("ART: Applied fallback art: %s", fallback_icon)
            return True
        except Exception as e:
            self.logger.error("ART: Even fallback art failed: %s", e)
            return False

    def build_art_dict(self, item: Dict[str, Any]) -> Dict[str, str]:
        """Build artwork dictionary from item data with version-specific handling"""
        import json
        import urllib.parse
        import re
        
        art = {}
        
        # Get art data from the art JSON field only
        item_art = item.get('art')
        if item_art:
            # Handle both dict and JSON string formats
            if isinstance(item_art, str):
                try:
                    item_art = json.loads(item_art)
                except (json.JSONDecodeError, ValueError):
                    item_art = {}

            if isinstance(item_art, dict):
                # Check Kodi version once for efficiency
                from lib.utils.kodi_version import get_kodi_major_version
                kodi_major = get_kodi_major_version()
                is_v19 = (kodi_major == 19)
                
                base_keys = ('poster', 'fanart', 'thumb', 'banner', 'landscape',
                             'clearlogo', 'clearart', 'discart', 'icon')
                keys = base_keys
                if item.get('media_type') == 'episode':
                    keys += tuple(prefix + '.' + key for prefix in ('season', 'tvshow')
                                  for key in base_keys)
                for art_key in keys:
                    art_value = item_art.get(art_key)
                    if isinstance(art_value, str) and art_value:
                        
                        # V19 Fix: Normalize to canonical format for image:// URLs
                        if is_v19 and art_value and art_value.startswith('image://'):
                            try:
                                # Extract inner URL and normalize encoding
                                if len(art_value) > 8:
                                    inner_url = art_value[8:]
                                    inner_content = inner_url.rstrip('/')
                                    
                                    if inner_content:
                                        # Check if already encoded
                                        has_percent = bool(re.search(r'%[0-9A-Fa-f]{2}', inner_content))
                                        has_unescaped = bool(re.search(r'[:/\?#\[\]@!$&\'()*+,;= ]', inner_content))
                                        
                                        if has_percent and not has_unescaped:
                                            normalized_url = f"image://{inner_content}/"
                                        else:
                                            encoded_inner = urllib.parse.quote(inner_content, safe='')
                                            normalized_url = f"image://{encoded_inner}/"
                                        
                                        art_value = normalized_url
                                        
                            except Exception as e:
                                self.logger.error("V19 ART: Failed to normalize %s URL: %s", art_key, e)
                        
                        art[art_key] = art_value

        # Kodi's spoiler-aware Icon fallback uses unqualified fanart.
        if item.get('media_type') == 'episode' and not art.get('fanart') and art.get('tvshow.fanart'):
            art['fanart'] = art['tvshow.fanart']

        # If we have poster but no thumb/icon, set them for list view compatibility
        if art.get('poster') and not art.get('thumb'):
            art['thumb'] = art['poster']
        if art.get('poster') and not art.get('icon'):
            art['icon'] = art['poster']

        return art
    
    def apply_type_specific_art(self, list_item: xbmcgui.ListItem, item_type: str, 
                               resource_path_func: Optional[Callable[[str], str]] = None) -> bool:
        """
        Apply type-specific artwork (list, folder, etc.) with comprehensive resource fallbacks.
        Uses dimensions and filename patterns to select best available resource artwork.
        
        Args:
            list_item: The ListItem to apply art to
            item_type: Type of item ('list', 'folder', etc.)
            resource_path_func: Function to get resource paths
            
        Returns:
            bool: True if art was applied successfully
        """
        try:
            # Define default fallbacks
            default_fallbacks = {
                'list': 'DefaultPlaylist.png',
                'folder': 'DefaultFolder.png'
            }
            
            if item_type not in default_fallbacks:
                return self._apply_fallback_art(list_item, 'DefaultFolder.png')
            
            # If no resource_path_func, use default fallback
            if not resource_path_func:
                return self._apply_fallback_art(list_item, default_fallbacks[item_type])
            
            # Build comprehensive art dict from resources
            art_dict = self._build_resource_art_dict(item_type, resource_path_func)
            
            if art_dict:
                list_item.setArt(art_dict)
                self.logger.debug("ART: Applied comprehensive resource art for %s with %d art types", 
                                item_type, len(art_dict))
                return True
            else:
                # No resources found, use default fallback
                return self._apply_fallback_art(list_item, default_fallbacks[item_type])
            
        except Exception as e:
            self.logger.error("ART: Failed to apply type-specific art for %s: %s", item_type, e)
            return self._apply_fallback_art(list_item, 'DefaultFolder.png')
    
    def _build_resource_art_dict(self, item_type: str, resource_path_func: Callable[[str], str]) -> Dict[str, str]:
        """
        Build comprehensive artwork dictionary from resource files based on type and dimensions.
        
        Args:
            item_type: Type of item ('list', 'folder', etc.)
            resource_path_func: Function to get resource paths
            
        Returns:
            Dictionary mapping art types to resource paths
        """
        import os
        
        art_dict = {}
        
        try:
            # Define filename patterns for each item type
            type_patterns = {
                'folder': ['folder', 'list_folder'],
                'list': ['playlist', 'list_playlist']
            }
            
            patterns = type_patterns.get(item_type, [])
            if not patterns:
                return art_dict
            
            # Get all available resource files
            available_files = [
                'banner.jpg', 'clearart.jpg', 'clearlogo.png', 'fanart.jpg', 
                'icon.jpg', 'landscape.jpg', 'thumb.jpg',
                'list_folder.jpg', 'list_folder_icon.png',
                'list_playlist.jpg', 'list_playlist_icon.png'
            ]
            
            # Filter files matching the item type patterns
            matching_files = []
            for filename in available_files:
                name_lower = filename.lower()
                if any(pattern in name_lower for pattern in patterns):
                    try:
                        file_path = resource_path_func(filename)
                        if os.path.exists(file_path):
                            matching_files.append((filename, file_path))
                    except:
                        pass
            
            # Also check generic resource files for fallback art types
            generic_files = ['banner.jpg', 'clearart.jpg', 'clearlogo.png', 
                           'fanart.jpg', 'landscape.jpg', 'thumb.jpg', 'icon.jpg']
            
            for filename in generic_files:
                try:
                    file_path = resource_path_func(filename)
                    if os.path.exists(file_path):
                        matching_files.append((filename, file_path))
                except:
                    pass
            
            # Build art dictionary based on filenames and dimensions
            for filename, file_path in matching_files:
                name_lower = filename.lower()
                
                # Determine art type based on filename
                if 'icon' in name_lower or name_lower == 'icon.jpg':
                    art_dict['icon'] = file_path
                elif 'banner' in name_lower:
                    art_dict['banner'] = file_path
                elif 'clearlogo' in name_lower or 'logo' in name_lower:
                    art_dict['clearlogo'] = file_path
                elif 'clearart' in name_lower:
                    art_dict['clearart'] = file_path
                elif 'fanart' in name_lower:
                    art_dict['fanart'] = file_path
                elif 'landscape' in name_lower:
                    art_dict['landscape'] = file_path
                elif 'thumb' in name_lower:
                    art_dict['thumb'] = file_path
                elif any(pattern in name_lower for pattern in patterns):
                    # Type-specific file - use filename heuristics
                    # .png files are typically icons, .jpg files are typically poster/thumb
                    if filename.endswith('.png'):
                        if 'icon' not in art_dict:
                            art_dict['icon'] = file_path
                    else:
                        if 'poster' not in art_dict:
                            art_dict['poster'] = file_path
                        if 'thumb' not in art_dict:
                            art_dict['thumb'] = file_path
            
            # Ensure minimum required art types
            if art_dict:
                # If we have poster but no thumb, use poster
                if 'poster' in art_dict and 'thumb' not in art_dict:
                    art_dict['thumb'] = art_dict['poster']
                # If we have thumb but no icon, use thumb
                if 'thumb' in art_dict and 'icon' not in art_dict:
                    art_dict['icon'] = art_dict['thumb']
                # If we only have icon, also use it for thumb
                if 'icon' in art_dict and 'thumb' not in art_dict:
                    art_dict['thumb'] = art_dict['icon']
                    
            self.logger.debug("Built resource art dict for %s: %s", item_type, list(art_dict.keys()))
            return art_dict
            
        except Exception as e:
            self.logger.error("Failed to build resource art dict: %s", e)
            return {}

class ContextMenuBuilder:
    """Unified context menu builder for consistent menu creation"""
    
    def __init__(self, addon_id: str):
        self.addon_id = addon_id
        self.logger = logger
    
    def build_context_menu(self, item_id: str, item_type: str, item_name: str = "", 
                          is_files_source: bool = False,
                          is_reserved: bool = False,
                          import_source_id: Optional[int] = None,
                          list_id: Optional[str] = None,
                          parent_folder_id: Optional[str] = None,
                          custom_actions: Optional[List[Tuple[str, str]]] = None) -> List[Tuple[str, str]]:
        """
        Build a context menu for an item based on type and source.
        
        Args:
            item_id: ID of the item
            item_type: Type of item ('list', 'folder', 'media_item', 'external', 'bookmark')
            item_name: Name of the item (for logging/compatibility)
            is_files_source: Whether the item originates from file import
            is_reserved: Whether the item is a reserved folder (like "Search History")
            import_source_id: Import source ID for file-sourced items
            list_id: List ID (for media items)
            parent_folder_id: Parent folder ID (for folders and lists, used for Add operations)
            custom_actions: List of (label, action_url) tuples to add
            
        Returns:
            List of (label, action_url) tuples for the context menu
        """
        try:
            from lib.ui.localization import L
            context_items = []
            
            # Build menus based on item type and source
            if item_type == 'list':
                if is_files_source:
                    # Lists from file import: Refresh Import, Delete Files Import, More...
                    context_items.extend([
                        (L(31027) or "Refresh Import", f"RunPlugin(plugin://{self.addon_id}/?action=refresh_files_import&import_source_id={import_source_id}&item_type=list&item_id={item_id})"),
                        (L(31026) or "Delete Files Import", f"RunPlugin(plugin://{self.addon_id}/?action=delete_files_import&import_source_id={import_source_id})"),
                    ])
                else:
                    # User-created lists: Rename, Delete, More... (Move and Export in More... submenu)
                    # Protected lists (reserved) only get More... option
                    if not is_reserved:
                        context_items.extend([
                            (L(31020) or "Rename", f"RunPlugin(plugin://{self.addon_id}/?action=rename_list&list_id={item_id})"),
                            (L(31021) or "Delete", f"RunPlugin(plugin://{self.addon_id}/?action=delete_list&list_id={item_id})"),
                        ])
                
                # More... option (always available, includes Move and Export options)
                context_items.append((L(31028) or "More...", f"RunPlugin(plugin://{self.addon_id}/?action=show_context_more_menu&item_type=list&item_id={item_id}&parent_folder_id={parent_folder_id or ''}&is_files_source={int(is_files_source)}&is_reserved={int(is_reserved)})"))
                
            elif item_type == 'folder':
                if is_files_source:
                    # Folders from file import: Refresh Import, Delete Files Import, More...
                    context_items.extend([
                        (L(31027) or "Refresh Import", f"RunPlugin(plugin://{self.addon_id}/?action=refresh_files_import&import_source_id={import_source_id}&item_type=folder&item_id={item_id})"),
                        (L(31026) or "Delete Files Import", f"RunPlugin(plugin://{self.addon_id}/?action=delete_files_import&import_source_id={import_source_id})"),
                    ])
                else:
                    # User-created folders: Rename, Delete, More... (Move and Export in More... submenu)
                    # Reserved folders (like "Search History") only get More... option
                    if not is_reserved:
                        context_items.extend([
                            (L(31020) or "Rename", f"RunPlugin(plugin://{self.addon_id}/?action=rename_folder&folder_id={item_id})"),
                            (L(31021) or "Delete", f"RunPlugin(plugin://{self.addon_id}/?action=delete_folder&folder_id={item_id})"),
                        ])
                
                # More... option (always available, includes Move and Export options)
                context_items.append((L(31028) or "More...", f"RunPlugin(plugin://{self.addon_id}/?action=show_context_more_menu&item_type=folder&item_id={item_id}&parent_folder_id={parent_folder_id or ''}&is_files_source={int(is_files_source)}&is_reserved={int(is_reserved)})"))
                
            elif item_type == 'media_item':
                if is_files_source:
                    # Media items in file-sourced lists: Refresh Import, Delete Files Import
                    context_items.extend([
                        (L(31027) or "Refresh Import", f"RunPlugin(plugin://{self.addon_id}/?action=refresh_files_import&import_source_id={import_source_id}&item_type=media_item&item_id={item_id})"),
                        (L(31026) or "Delete Files Import", f"RunPlugin(plugin://{self.addon_id}/?action=delete_files_import&import_source_id={import_source_id})"),
                    ])
                else:
                    # User-managed media items: context-dependent actions
                    if list_id:
                        # Inside a list: show Remove from List
                        context_items.append((L(31010) or "Remove from List", f"RunPlugin(plugin://{self.addon_id}/?action=remove_from_list&list_id={list_id}&item_id={item_id})"))
                    else:
                        # Outside a list: show Add to List
                        context_items.append(("Add to List", f"RunPlugin(plugin://{self.addon_id}/?action=add_to_list&media_item_id={item_id})"))
                
            elif item_type == 'external':
                # External items: Remove, Add to List, More...
                if list_id:
                    context_items.append(("Remove", f"RunPlugin(plugin://{self.addon_id}/?action=remove_from_list&list_id={list_id}&item_id={item_id})"))
                context_items.append(("Add to List", f"RunPlugin(plugin://{self.addon_id}/?action=add_to_list&item_id={item_id})"))
                context_items.append(("More...", f"RunPlugin(plugin://{self.addon_id}/?action=show_context_more_menu&item_type=external&item_id={item_id}&list_id={list_id or ''})"))
                
            elif item_type == 'bookmark':
                # Bookmarks: Rename, Remove, Add to List, More...
                context_items.extend([
                    ("Rename", f"RunPlugin(plugin://{self.addon_id}/?action=rename_bookmark&bookmark_id={item_id})"),
                    ("Remove", f"RunPlugin(plugin://{self.addon_id}/?action=remove_bookmark&bookmark_id={item_id})"),
                    ("Add to List", f"RunPlugin(plugin://{self.addon_id}/?action=add_bookmark_to_list&bookmark_id={item_id})"),
                    ("More...", f"RunPlugin(plugin://{self.addon_id}/?action=show_context_more_menu&item_type=bookmark&item_id={item_id})"),
                ])
            
            # Add universal "Hide/Show Tools & Options" toggle entry
            from lib.config.config_manager import get_config
            config = get_config()
            show_tools_item = config.get_bool('show_tools_menu_item', True)
            
            if show_tools_item:
                toggle_label = "Hide Tools & Options Menu Item"
            else:
                toggle_label = "Show Tools & Options Menu Item"
            
            context_items.append((toggle_label, f"RunPlugin(plugin://{self.addon_id}/?action=toggle_tools_menu_item)"))
            
            # Add custom actions
            if custom_actions:
                context_items.extend(custom_actions)
            
            self.logger.debug("CONTEXT: Built context menu for %s '%s' (files_source=%s) with %d items", 
                            item_type, item_id, is_files_source, len(context_items))
            return context_items
            
        except Exception as e:
            self.logger.error("CONTEXT: Failed to build context menu for %s '%s': %s", item_type, item_id, e)
            return []

# Convenience functions for common operations
def create_simple_listitem(title: str, plot: Optional[str] = None, addon_id: str = "", 
                          is_playable: bool = False, icon: Optional[str] = None) -> xbmcgui.ListItem:
    """
    Create a simple ListItem with basic metadata and properties.
    
    Args:
        title: The title for the ListItem
        plot: Optional plot/description
        addon_id: Addon ID for metadata manager
        is_playable: Whether the item should be playable
        icon: Optional icon to set
        
    Returns:
        Configured ListItem
    """
    try:
        list_item = xbmcgui.ListItem(label=title, offscreen=True)
        
        # Set metadata
        metadata_manager = ListItemMetadataManager(addon_id)
        metadata_manager.set_basic_metadata(list_item, title, plot, "simple")
        
        # Set properties
        property_manager = ListItemPropertyManager()
        property_manager.set_standard_properties(list_item, is_playable=is_playable)
        
        # Set art if provided
        if icon:
            art_manager = ListItemArtManager(addon_id)
            art_manager.apply_art(list_item, {'icon': icon, 'thumb': icon})
        
        return list_item
        
    except Exception as e:
        logger.error("SIMPLE: Failed to create simple listitem for '%s': %s", title, e)
        # Return basic listitem as fallback
        return xbmcgui.ListItem(label=title, offscreen=True)