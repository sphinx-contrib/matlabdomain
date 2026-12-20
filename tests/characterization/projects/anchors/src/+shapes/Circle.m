classdef Circle < handle
    % CIRCLE A circle.
    properties
        % Radius of the circle.
        radius = 1
    end
    events
        % Changed is sent when the radius changes.
        Changed
    end
    methods
        function obj = Circle(radius)
            % CIRCLE Make a circle.
            obj.radius = radius;
        end
        function a = area(obj)
            % AREA Area of the circle.
            a = pi * obj.radius^2;
        end
    end
end
