classdef (Abstract) Shape < handle
    % SHAPE Superclass of the shapes in this namespace.
    %
    %   Every shape has a name and a fill color, and can describe itself.
    %
    %   Shape Properties:
    %     Name - Display name
    %     Color - Fill color
    %
    %   Shape Methods:
    %     describe - One line about the shape
    %     area - The area of the shape
    %
    %   See also shapes.Circle, shapes.Color

    properties
        Name (1,1) string = "shape"  % Display name
    end

    properties (SetAccess = protected)
        Color (1,1) shapes.Color = shapes.Color.Red  % Fill color
    end

    properties (Abstract)
        Corners  % The number of corners, which each shape gives
    end

    methods (Sealed)
        function text = describe(obj)
            % DESCRIBE One line about the shape, such as "circle (Red)".
            text = sprintf("%s (%s)", obj.Name, string(obj.Color));
        end
    end

    methods (Abstract)
        % AREA The area of the shape, which each shape computes.
        a = area(obj)

        % SHAPES.UTIL.BOX Convert the shape to the box around it.
        b = shapes.util.Box(obj)
    end
end
