from pygame.display import set_caption as set_display_caption
from pygame.display import set_mode as set_display_mode
from pygame.display import flip as display_flip
from pygame.locals import RESIZABLE
from pygame.font import SysFont
from pygame.time import Clock
from pygame import Surface
import pygame

from numpy import savetxt, column_stack

# from threading import Thread

from src.objects import Camera, SampleManager, ImpactManager
from src.enums import MouseButton, State, Zoom, Statistic
from config import BACKGROUND_COLOR

import src.data_analysis as figures
import src.user_interface as UI


class ImpactEditor:
    """
    PyGame application for identifying and analyzing surface impacts on height maps.
    """
    
    def __init__(self, window_size: tuple[int, int] = (1280, 720)) -> None:
        
        # Initializes PyGame library.
        pygame.init()
        
        # Initialises helper classes.
        self.clock: Clock = Clock()
        self.camera: Camera = Camera()
        self.samples: SampleManager = SampleManager(self.camera)
        self.impacts: ImpactManager = ImpactManager(self.camera, self.samples)
        self.user_interface: UI.UserInterface = UI.UserInterface(self.impacts.save_impacts)
        
        # Initialises state variables.
        self.state: State = State.OBSERVING
        self.key_held: dict[int, bool] = {pygame.K_UP: False, pygame.K_DOWN: False, pygame.K_LCTRL: False}
        
        # Creates window, loads user interface and shows loading overlay.
        self.screen: Surface = set_display_mode(window_size, RESIZABLE)
        pygame.display.set_icon(pygame.image.load("favicon.png"))
        self.user_interface.loading_screen(self.screen, "Loading", "Chargement des données...")
        
        # Loads the samples and the user interface.
        self.samples.load_samples()
        self.impacts.load_impacts()
        self.load_user_interface()

        self.display_impacts = True
        
        # Starts the main loop.
        self.running = True

    def run(self) -> None:
        """
        Main application loop that handles events, updates states, and refreshes the display.
        """
        
        while self.running:
            
            # Fills window with background color
            self.screen.fill(BACKGROUND_COLOR)
            
            # Updates window title with current profile and sample.
            set_display_caption(f"Surface Impact Identification - Edition ({self.samples.profile}) [{self.samples.current_sample.title}]")
            
            # Handles mouse and keyboard input events.
            self.handle_events()
            
            # Renders current sample and impacts.
            self.samples.draw(self.screen, self.user_interface.toggles['color'])
            if self.display_impacts:
                self.impacts.draw(self.screen, self.user_interface.toggles['depth'], self.user_interface.toggles['peek'])
            
            # Draws overlay UI elements.
            self.user_interface.render(self.screen)
            
            # Updates display and caps frame rate to 60 FPS.
            display_flip()
            self.clock.tick(40)
            
        pygame.quit()
    
    def handle_events(self) -> None:
        """
        Handles user interactions (mouse and keyboard) and updates application state accordingly.
        """
        
        for event in pygame.event.get():
            
            match event.type:
                
                # Handles window close (X button).
                case pygame.QUIT:
                    
                    self.running = self.user_interface.confirm_quit() if self.impacts.pending_changes() else False

                # Handles key presses.
                case pygame.KEYDOWN:
                    match event.key:

                        case pygame.K_ESCAPE:
                            self.running = self.user_interface.confirm_quit() if self.impacts.pending_changes() else False

                        case pygame.K_q:
                            if self.key_held[pygame.K_LCTRL]:
                                self.running = False
                            
                        case pygame.K_UP:
                            self.key_held[pygame.K_UP] = True
                            
                        case pygame.K_DOWN:
                            self.key_held[pygame.K_DOWN] = True
                        
                        case pygame.K_LCTRL:
                            self.key_held[pygame.K_LCTRL] = True

                        case pygame.K_s:
                            if self.key_held[pygame.K_LCTRL]:

                                self.user_interface.loading_screen(self.screen, "Saving", "Sauvegarde en cours...")
                                self.impacts.save_impacts()

                        # TODO: add a method handling non-system key bindings
                        # case _:
                        #     self.key_bindings(event.key)

                # Handles key releases.
                case pygame.KEYUP:
                    match event.key:
                        
                        case pygame.K_UP:
                            self.key_held[pygame.K_UP] = False
                            
                        case pygame.K_DOWN:
                            self.key_held[pygame.K_DOWN] = False

                        case pygame.K_LCTRL:
                            self.key_held[pygame.K_LCTRL] = False

                # Handles mouse button presses.
                case pygame.MOUSEBUTTONDOWN:
                    if not self.user_interface.handle_click(event.pos):
                        match event.button:
                            
                            case MouseButton.LEFT:
                                
                                if self.state == State.OBSERVING:
                                    # Edits closest impact is close enof.
                                    if self.impacts.select_impact(event.pos):
                                        
                                        self.state = State.EDITING
                                    
                                    # Adds an impact an edits it if possible.
                                    elif self.impacts.add_impact_at(event.pos):
                                        
                                        self.impacts.select_impact(event.pos)
                                        self.state = State.EDITING

                                if self.state == State.EDITING:
                                    
                                    if self.impacts.start_edit(event.pos):
                                        
                                        self.state = State.MODIFYING
                                    
                                    elif (
                                        not self.impacts.select_impact(event.pos)
                                        and self.impacts.add_impact_at(event.pos)
                                    ):
                                        self.impacts.select_impact(event.pos)
                            
                            case MouseButton.MIDDLE:
                                # Starts camera drag.
                                self.camera.start_drag(event.pos)
                                self.state = State.MOVING
                                
                            case MouseButton.RIGHT:
                                    
                                if self.state == State.OBSERVING:
                                    # Begins erase mode on right click (if no UI).
                                    self.state = State.ERASING
                                    self.impacts.erase_impacts(event.pos)
                                
                                elif self.state == State.EDITING:
                                    
                                    self.impacts.deselect_impact()
                                    self.state = State.OBSERVING

                            case MouseButton.SCROLL_UP:
                                self.camera.zoom_at(event.pos, Zoom.IN)
                                
                            case MouseButton.SCROLL_DOWN:
                                self.camera.zoom_at(event.pos, Zoom.OUT)
                
                # Handles mouse button release.
                case pygame.MOUSEBUTTONUP:
                    match event.button:
                        
                        case MouseButton.LEFT:
                                
                            if self.state == State.MODIFYING:
                                    
                                self.impacts.stop_edit()
                                self.state = State.EDITING
                            
                        case MouseButton.MIDDLE:
                            self.camera.stop_drag()
                            self.state = State.OBSERVING if self.impacts.selected_impact is None else State.EDITING
                            
                        case MouseButton.RIGHT:
                            
                            if self.state == State.ERASING:
                                
                                self.state = State.OBSERVING

                # Handles mouse motion.
                case pygame.MOUSEMOTION:
                    
                    if self.state == State.MOVING:
                        # Moves camera with mouse.
                        self.camera.drag(event.pos)
                        
                    elif self.state == State.MODIFYING:
                        # Moves selected impact point.
                        self.impacts.edit(event.pos)

                    elif self.state == State.ERASING:
                        # Erases on hover while erasing.
                        self.impacts.erase_impacts(event.pos)
        
        # Adjusts brush size if UP or DOWN arrow keys are held
        if self.key_held[pygame.K_UP]:
            self.impacts.action_radius = min(self.impacts.action_radius + 1, 50)
        elif self.key_held[pygame.K_DOWN]:
            self.impacts.action_radius = max(self.impacts.action_radius - 1, 5)
        
    def load_user_interface(self) -> None:
        """
        Initializes and returns the user interface components (brush, statistics panel, scale, ruler, action bar).
        """
        
        # Callback to go to next sample
        def next_sample() -> None:
            
            self.impacts.deselect_impact()
            self.state = State.OBSERVING
            self.samples.next()
        
        # Callback to go to previous sample
        def previous_sample() -> None:
            
            self.impacts.deselect_impact()
            self.state = State.OBSERVING
            self.samples.previous()
        
        # Callback to trigger sample save.
        def save_impacts() -> None:
            
            self.user_interface.loading_screen(self.screen, "Saving", "Sauvegarde en cours...")
            self.impacts.save_impacts()
        
        self.user_interface.load(
            
            # Brush overlay that reflects current brush size, zoom and mode.
            UI.Brush(
                get_state=lambda: self.state,
                get_action_radius=lambda: self.impacts.action_radius
            ),
            
            # Impact selection and resizing interface.
            UI.SelectedImpact(
                get_selected_impact=lambda: self.impacts.selected_impact,
                camera_to_screen=self.camera.array_to_screen,
                get_zoom=lambda: self.camera.zoom
            ),
            
            # Panel displaying real-time impact statistics.
            UI.StatisticsPannel(
                (
                    UI.Statistic("Nombre Impacts: {}", lambda: len(self.impacts.current_sample_impacts)),
                    UI.Statistic("Moyenne prof: {:.2f} μm", lambda: self.impacts.get_depth_stats(Statistic.MEAN)),
                    UI.Statistic("Minimum prof: {:.2f} μm", lambda: self.impacts.get_depth_stats(Statistic.MIN)),
                    UI.Statistic("Maximum prof: {:.2f} μm", lambda: self.impacts.get_depth_stats(Statistic.MAX)),
                    UI.Statistic("Écart type prof: {:.2f} μm", lambda: self.impacts.get_depth_stats(Statistic.STD))
                ),
                is_toggled=lambda: self.user_interface.toggles['data']
            ),
            
            # Bottom-right scale bar showing measurement references.
            UI.Scale(
                samples=self.samples,
                is_toggled=lambda: self.user_interface.toggles['scale'],
                is_colored=lambda: self.user_interface.toggles['color'],
                position=lambda: (self.screen.get_width() - 272, self.screen.get_height() - 50)
            ),
            
            # On-screen ruler for spatial measurements.
            UI.Ruler(
                camera=self.camera,
                get_current_sample=lambda: self.samples.current_sample,
                get_screen_size=self.screen.get_size,
                is_toggled=lambda: self.user_interface.toggles['ruler']
            ),
            
            # Top action bar containing UI buttons.
            UI.ActionBar(
                UI.ButtonSettings(SysFont("consolas", 14)),
                (
                    # Dropdown menu for file settings.
                    UI.ButtonList("Fichier", {
                        "Échantillon suivant": next_sample,
                        "Échantillon précédent": previous_sample,
                        "Sauvegarder": save_impacts
                    }),
                    
                    # Dropdown menu for display settings.
                    UI.ButtonList("Affichage", {
                        "Données": lambda: self.user_interface.toggle('data'),
                        "Impacts": lambda: setattr(self, "display_impacts", not self.display_impacts),
                        "Échelle": lambda: self.user_interface.toggle('scale'),
                        "Couleurs": lambda: self.user_interface.toggle('color'),
                        "Profondeurs": lambda: self.user_interface.toggle('depth'),
                        "Bourrelets": lambda: self.user_interface.toggle('peek'),
                        "Graduations": lambda: self.user_interface.toggle('ruler')
                    }),
                    
                    # Dropdown for switching between profiles.
                    UI.ButtonList("Profil", self.samples.get_profiles()),
                    
                    # Button to open the statistics plot.
                    UI.Button("Statistiques", self.data_analysis("GLOB_DEFAULT")),
                    
                    # Button to open the impact plot.
                    UI.Button("Topography", self.data_analysis("LOC_surface")).set_visibility(
                        lambda: self.impacts.selected_impact != None
                    ),

                    # Button to export all impacts of the current sample to CSV.
                    UI.Button("Export CSV", self.data_analysis("LOC_export")
                    ),
                ),
                get_screen_width=self.screen.get_width
            )
        )
        
    def data_analysis(self, analysis_name: str) -> None:

        match analysis_name:

            case "GLOB_DEFAULT":
                def glob_default():
                    copper_25 = self.impacts.get_stats("CuP_25percent_1s_bande.txt")
                    inconel_25 = self.impacts.get_stats("IN_25percent_1s_bd.txt")
                    copper_50 = self.impacts.get_stats("CuP_50percent_1s_bande.txt")
                    inconel_50 = self.impacts.get_stats("IN_50percent_1s_bd.txt")
                    
                    figures.global_dashboard([
                        [inconel_25, "Inconel 25%", '#7e8d9b', ['inconel', '25']],
                        [inconel_50, "Inconel 50%", '#4e5a65', ['inconel', '50']],
                        [copper_25, "Cuivre 25%", "#ff8c00", ['cuivre', '25']],
                        [copper_50, "Cuivre 50%", "#985400", ['cuivre', '50']]
                    ])

                    # figures.radius_x_stats_by_depth_bin(copper_25, "Cuivre 25%")
                    # export1 = column_stack([copper_25['trough_depth'], copper_25['peak_depth']])
                    # savetxt('h_cuivre25.csv', export1, header='Ztrough Zpeak', comments='', fmt='%.6f')
                    # export2 = column_stack([copper_50['trough_depth'], copper_50['peak_depth']])
                    # savetxt('h_cuivre50.csv', export2, header='Ztrough Zpeak', comments='', fmt='%.6f')
                                    
                return glob_default

            case "LOC_surface":
                def loc_surface():
                    if self.impacts.selected_impact is not None:
                        geometry, impact_info = self.impacts.selected_impact.get_impact_height_map(self.samples.current_height_map)
                        figures.impact_surface(geometry, impact_info)
                
                return loc_surface
            
            case "LOC_export":
                def loc_export():
                    from csv import writer

                    lignes = []
                    for impact in self.impacts.current_sample_impacts:
                        geometry, impact_info = impact.get_impact_height_map(
                            self.samples.current_height_map)
                        m = figures.impact_metrics(geometry, impact_info)
                        lignes.append([
                            m["theta_pic_deg"],
                            m["ztrough_um"],
                            m["zpeak_profil_um"],
                            m["zopp_um"],
                        ])

                    nom_fichier = f"export_{self.samples.current_sample.title}.csv"
                    with open(nom_fichier, "w", newline="") as f:
                        w = writer(f, delimiter=";")
                        w.writerow(["theta_pic_deg", "ztrough_um",
                                    "zpeak_profil_um", "zopp_um"])
                        w.writerows(lignes)

                    print(f"Export écrit : {nom_fichier} ({len(lignes)} impacts)")

                return loc_export