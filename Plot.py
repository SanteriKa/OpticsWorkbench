import numpy as np
import matplotlib.pyplot as plt
import FreeCADGui as Gui
from FreeCAD import activeDocument
import os
import Ray

from PySide.QtCore import QT_TRANSLATE_NOOP

_icondir_ = os.path.join(os.path.dirname(__file__), 'icons')
        
import FreeCAD as App
import Part
import numpy as np
import matplotlib.pyplot as plt

class PlotRayHits():
    '''This class will be loaded when the workbench is activated in FreeCAD. You must restart FreeCAD to apply changes in this class'''
    
    @staticmethod
    def wavelength_to_rgb(wavelength, gamma=0.8):
        '''
        Converts a physical wavelength (nm) to an RGB tuple (0-1).
        Based on the visible spectrum (380-750nm).
        '''
        wavelength = float(wavelength)
        if wavelength >= 380 and wavelength <= 440:
            attenuation = 0.3 + 0.7 * (wavelength - 380) / (440 - 380)
            R = (-(wavelength - 440) / (440 - 380)) * attenuation
            G = 0.0
            B = (1.0) * attenuation
        elif wavelength >= 440 and wavelength <= 490:
            R = 0.0
            G = (wavelength - 440) / (490 - 440)
            B = 1.0
        elif wavelength >= 490 and wavelength <= 510:
            R = 0.0
            G = 1.0
            B = -(wavelength - 510) / (510 - 490)
        elif wavelength >= 510 and wavelength <= 580:
            R = (wavelength - 510) / (580 - 510)
            G = 1.0
            B = 0.0
        elif wavelength >= 580 and wavelength <= 645:
            R = 1.0
            G = -(wavelength - 645) / (645 - 580)
            B = 0.0
        elif wavelength >= 645 and wavelength <= 750:
            attenuation = 0.3 + 0.7 * (750 - wavelength) / (750 - 645)
            R = (1.0) * attenuation
            G = 0.0
            B = 0.0
        else:
            # Invisible light (UV/IR) defaults to grey
            R = 0.5
            G = 0.5
            B = 0.5
            
        return (R, G, B)

    def plot3D(selectedObjList):
        
        if len(selectedObjList) > 0:
            coords_per_beam = []
            colors_per_beam = [] # New list to store color for each point
            
            for eachObject in selectedObjList:
                try:
                    if hasattr(eachObject, "Proxy") and hasattr(eachObject.Proxy, "isOpticalObject"): 
                        # Note: Ray.isOpticalObject might not be available here, checking safely
                        
                        # Get all attributes that look like hit data
                        hit_attributes = [attr for attr in dir(eachObject) if attr.startswith('HitCoordsFrom')]
                        
                        for attr in hit_attributes:
                            # 1. Get the coordinates
                            hit_points = getattr(eachObject, attr)
                            
                            # 2. Find the Source Name from the attribute string
                            # The attribute is usually 'HitCoordsFrom_LaserLabel'
                            source_label = attr.replace("HitCoordsFrom", "")
                            
                            # 3. Find the Source Object and its Wavelength
                            color = (0, 0, 1) # Default blue
                            source_obj = App.ActiveDocument.getObject(source_label)
                            
                            if source_obj and hasattr(source_obj, "Wavelength"):
                                wl = source_obj.Wavelength
                                color = PlotRayHits.wavelength_to_rgb(wl)
                            
                            # 4. Append Data
                            coords_per_beam.append(hit_points)
                            # Create a list of the same color for every point in this batch
                            colors_per_beam.append([color] * len(hit_points))

                    else:
                        print(f"Ignoring: {eachObject.Label}")
                except Exception as e:
                    print(f"Error processing {eachObject.Label}: {e}")

            # Flatten the lists
            # coords_per_beam is a list of lists of points. Flatten to a single array of points.
            if len(coords_per_beam) > 0:
                all_coords = np.concatenate(coords_per_beam)
                all_colors = np.concatenate(colors_per_beam) # Flatten colors to match coords
                
                # Split X, Y, Z
                x = all_coords[:,0]
                y = all_coords[:,1]
                z = all_coords[:,2]
                
                # Check variance to decide 2D vs 3D plot
                # (Using numpy var/std is safer than checking only start vs current)
                xpresent = np.ptp(x) > 1e-5 # ptp is "peak to peak" (max - min)
                ypresent = np.ptp(y) > 1e-5
                zpresent = np.ptp(z) > 1e-5
        
                fig = plt.figure()
                ax = None
                
                if xpresent and ypresent and zpresent:  
                    ax = fig.add_subplot(projection='3d')
                    ax.scatter(x, y, z, c=all_colors) # Added c argument
                    ax.set_xlabel('X-axis')
                    ax.set_ylabel('Y-axis')
                    ax.set_zlabel('Z-axis')
                else:
                    ax = fig.add_subplot()
                    if not zpresent:
                        ax.scatter(x, y, c=all_colors) 
                        ax.set_xlabel('X-axis')
                        ax.set_ylabel('Y-axis')
                    elif not ypresent:
                        ax.scatter(x, z, c=all_colors)
                        ax.set_xlabel('X-axis')
                        ax.set_ylabel('Z-axis')
                    else:
                        ax.scatter(y, z, c=all_colors)
                        ax.set_xlabel('Y-axis')
                        ax.set_ylabel('Z-axis')
    
                plt.show()
            else:
                print("No ray hits were found on selected objects.")
                

class RayHits2CSV():
    '''This class will be loaded when the workbench is activated in FreeCAD. You must restart FreeCAD to apply changes in this class'''

    def Activated(self):
        '''Will be called when the feature is executed.'''
        # Generate commands in the FreeCAD python console to plot ray hits for selected absorber
        Gui.doCommand('import OpticsWorkbench')
        Gui.doCommand('OpticsWorkbench.Hits2CSV()')


    def IsActive(self):
        '''Here you can define if the command must be active or not (greyed) if certain conditions
        are met or not. This function is optional.'''
        if activeDocument():    
            return(True)
        else:
            return(False)

    def GetResources(self):
        '''Return the icon which will appear in the tree view. This method is optional and if not defined a default icon is shown.'''
        return {'Pixmap'  : os.path.join(_icondir_, 'ExportCSV.svg'),
                'Accel' : '', # a default shortcut (optional)
                'MenuText': QT_TRANSLATE_NOOP('Hits2CSV', 'Ray Hits to Spreadsheet'),
                'ToolTip' : QT_TRANSLATE_NOOP('Hits2CSV', 'Export Ray Hits to Spreadsheet') }
                

Gui.addCommand('RayHits', PlotRayHits())
Gui.addCommand('Hits2CSV', RayHits2CSV())
                