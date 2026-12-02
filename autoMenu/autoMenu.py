# ////////////////////////////////////////////////////////////////////
# CC_CompositingCompanion - autoMenu.py
# ////////////////////////////////////////////////////////////////////

import nuke
import sys
import os
import re

from variables import CCVariables
ccVars = CCVariables()

# ----- Directory paths -----
ICONS_DIR  = ccVars.ICONS_DIR
TEMPLATES_DIR = ccVars.TEMPLATES_DIR
GIZMOS_DIR = ccVars.GIZMOS_DIR
CC_VERSION = ccVars.CC_VERSION
CC_VERSION_DATE = ccVars.CC_VERSION_DATE
CC_AUTHOR = ccVars.CC_AUTHOR
CC_CONTACT = ccVars.CC_CONTACT
CC_WEBSITE = ccVars.CC_WEBSITE





# ///////////////////////////////////////////////////////////////////
# Helpers
# ///////////////////////////////////////////////////////////////////

def _icon(filename):
    """Return the absolute path for an icon file, or None if it doesn't exist."""

    path = os.path.join(ICONS_DIR, f"{filename}_icon.png")

    return path

def _label(raw_name):
    return raw_name.replace("_", " ")
 
 
def _load_template(path):
    """Paste a .nk template into the current Nuke script at the viewer centre"""
    nuke.nodePaste(path)
 
 
def _load_gizmo(name):
    """Create a gizmo node by class name (Nuke must have it on its plugin path)"""
    nuke.createNode(name)


def _run_tool(path):
    exec(open(path).read(), {"__file__":path})

def _run(p):
    ns = {"__file__": p}
    exec(open(p).read(), ns)
    ns["run"]()
 
 




# ////////////////////////////////////////////////////////////////////
# Menu item factory
# ////////////////////////////////////////////////////////////////////
 
def _make_template_command(path):
    return lambda p=path: _load_template(p)
 
 
def _make_gizmo_command(name):
    return lambda n=name: _load_gizmo(n)


def _make_tool_command(path):
    return lambda p=path: _run_tool(p)


def _make_runableTool_command(path):
    return lambda p=path: _run(p)



# ////////////////////////////////////////////////////////////////////
# Menu builder
# ////////////////////////////////////////////////////////////////////

class CCMenuBuilder:

    def __init__(self, pluginRoot):
        self.pluginRoot  = pluginRoot
        self.templatesDir = os.path.join(pluginRoot, "templates")
        self.gizmosDir    = os.path.join(pluginRoot, "gizmos")
        self.iconsDir     = os.path.join(pluginRoot, "icons")
        self.externalDir  = os.path.join(pluginRoot, "external")
        self.toolsDir     = os.path.join(pluginRoot, "tools")
        self.pluginDir    = os.path.join(pluginRoot, "plugins")
 
        # Register gizmos dirs with Nuke
        if os.path.isdir(self.gizmosDir):
            nuke.pluginAddPath(self.gizmosDir)

    def createCCMenu(self, pluginRoot):
        """
        Build the Compositing Companion menu.
        """

        try:
            toolbar = nuke.menu("Nodes")
            tb_ccMenu = toolbar.addMenu("CompositingCompanion", icon = _icon("compositingCompanion"))

            # ----- Templates submenu -----
            self._buildTemplatesMenu(tb_ccMenu)
            # ----- Gizmos submenu -----
            self._buildGizmosMenu(tb_ccMenu)
            # ----- External submenu -----
            self._buildExternalMenu(tb_ccMenu)

            menubar = nuke.menu("Nuke")
            mb_ccMenu = menubar.addMenu("[CC]")
            mb_ccMenu_tools = mb_ccMenu.addMenu("Tools")
            mb_ccMenu_about = mb_ccMenu.addMenu("About")

            #---- Tools submenu -----
            self._buildToolsMenu(mb_ccMenu_tools)

            #---- About submenu -----
            mb_ccMenu_about.addCommand("Info", lambda: nuke.message(f"Compositing Companion \nv{CC_VERSION} | {CC_VERSION_DATE}\n\nDeveloped by: {CC_AUTHOR}\nContact: {CC_CONTACT}\n\nWebsite: {CC_WEBSITE}"))

            # ----- Load Plugins -----
            self._loadPlugins()


        except Exception as e:
            nuke.message("[CC] Error when building menu: {}".format(e))
            raise



    def _buildTemplatesMenu(self, parentMenu):
        """Build the "Templates" submenu"""
        templatesMenu = parentMenu.addMenu("CC_Templates", icon = _icon("template"))
        self._scanDirectory(self.templatesDir, templatesMenu, ".nk", _make_template_command)


    
    def _buildGizmosMenu(self, parentMenu):
        """Build the "Gizmos" submenu"""
        gizmosMenu = parentMenu.addMenu("CC_Gizmos", icon = _icon("gizmo"))
        self._scanDirectory(self.gizmosDir, gizmosMenu, ".gizmo", _make_gizmo_command)
        self._scanDirectory(self.gizmosDir, gizmosMenu, ".nk", _make_template_command)
    


    def _buildExternalMenu(self, parentMenu):
        """Build the "External" submenu (for items that are not stored in the plugin folders)"""
        externalMenu = parentMenu.addMenu("External", icon = _icon("externalIcon"))
        self._scanDirectory(self.externalDir, externalMenu, ".gizmo", _make_gizmo_command)
        self._scanDirectory(self.externalDir, externalMenu, ".nk", _make_template_command)

    

    def _buildToolsMenu(self, parentMenu):
        """Build the top menu"""
        self._scanDirectory(self.toolsDir, parentMenu, ".py", _make_runableTool_command, shortcut="embeded")
    

    def _loadPlugins(self):
        "load plugins"

        try:
            entries = sorted(os.listdir(self.pluginDir))
        except OSError as e:
            print("[CC] Error accessing directory '{}': {}".format(entries, e))
            return

        for entry in entries:
            path = os.path.join(self.pluginDir, entry)
            print(f'[CC] Plugins Detected: {entry}')
            try:
                nuke.pluginAddPath(path)
            except:
                print(f'[CC] Could not load plugin {entry} at {path}')

    


    def _scanDirectory(self, directory, parentMenu, extension, commandFn, shortcut=False):
        """Scan directory and create sub menus and items"""
        try:
            entries = sorted(os.listdir(directory))
        except OSError as e:
            print("[CC] Error accessing directory '{}': {}".format(directory, e))
            return
        
        for entry in entries:
            path = os.path.join(directory, entry)

            if os.path.isdir(path) and entry != "__pycache__" and not entry.startswith("utils"):

                # Get element basics
                sub_label = _label(entry)
                sub_icon = _icon(entry)

                # Create Submenu and scan it recursively
                sub_menu = parentMenu.addMenu(sub_label, icon=sub_icon)
                self._scanDirectory(path, sub_menu, extension, commandFn, shortcut=shortcut)
            
            if os.path.isfile(path) and entry.lower().endswith(extension):
                entry_name = entry[:-len(extension)]
                entry_label = _label(entry_name)
                entry_icon = _icon(entry_name)

                keyShortcut=None
                if shortcut == "embeded":
                    try:
                        import importlib.util

                        spec = importlib.util.spec_from_file_location(entry, path)
                        target_module = importlib.util.module_from_spec(spec)
                        spec.loader.exec_module(target_module)

                        value = getattr(target_module, "keyShortCut", None)

                        keyShortcut = value
                    except:
                        #print(f'[CC] could not load shortcut for {entry}') 
                        pass

                parentMenu.addCommand(entry_label, commandFn(path), icon=entry_icon, shortcut=keyShortcut)





