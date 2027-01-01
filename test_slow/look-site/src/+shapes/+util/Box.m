classdef (ConstructOnLoad, HandleCompatible) Box
    % BOX A width and a height, the box around a shape.
    %
    %   The class attributes ConstructOnLoad and HandleCompatible are not
    %   shown. Width is validated by shapes.util.mustBeSize, a validator in
    %   a namespace.
    %
    %   :Units: the units of the shape
    %   :Example: ``b = shapes.util.Box(2, 1)``

    properties
        Width (1,1) double {shapes.util.mustBeSize} = 0  % Width of the box
        Height (1,1) double = 0  % Height of the box
    end

    methods
        function obj = Box(w, h)
            % BOX Create a box.
            obj.Width = w;
            obj.Height = h;
        end
    end
end
