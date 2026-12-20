classdef Shape
    % Shape A shape.
    %   Its area is computed by area(); scale changes it.
    %
    %   Shape Properties:
    %       Width - The width.
    %
    %   Shape Methods:
    %       area - The area.
    %
    %   See also tool, area, Width
    properties
        Width = 1 % The width.
    end
    methods
        function a = area(obj)
            % area The area.
            a = obj.Width^2;
        end
    end
end
