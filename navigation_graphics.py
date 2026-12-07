"""Draw the computed pedestrian GPS on the ground and on the minimap."""
import vtk
class RouteVisual:
    def __init__(self,world,minimap):
        self.key=None;self.actors=[]
        for renderer,z,tube in ((world,.16,True),(minimap,.27,False)):
            data=vtk.vtkPolyData();mapper=vtk.vtkPolyDataMapper()
            if tube:
                source=vtk.vtkTubeFilter();source.SetInputData(data);source.SetRadius(.065);source.SetNumberOfSides(8);source.CappingOn();mapper.SetInputConnection(source.GetOutputPort())
            else:mapper.SetInputData(data)
            actor=vtk.vtkActor();actor.SetMapper(mapper);actor.GetProperty().LightingOff();actor.GetProperty().SetLineWidth(3.5);actor.SetVisibility(False);renderer.AddActor(actor);self.actors.append((actor,data,z))
    def update(self,route,kind,weapon_path_visible=False):
        # GPS still computes safe turns; only its visual connector is hidden.
        if kind in ('agency','spy') or (kind=='weapon' and not weapon_path_visible):route=()
        key=(route,kind)
        if key==self.key:return
        self.key=key
        for a,data,z in self.actors:
            a.SetVisibility(len(route)>1)
            if len(route)<2:continue
            pts=vtk.vtkPoints();line=vtk.vtkCellArray();line.InsertNextCell(len(route))
            for i,(x,y) in enumerate(route):pts.InsertNextPoint(x,y,z);line.InsertCellPoint(i)
            data.SetPoints(pts);data.SetLines(line);data.Modified();a.GetProperty().SetColor(*((1.,.22,.29) if kind=='hospital' else (.15,1.,.94)))
