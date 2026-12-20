classdef Circle < handle
    % Circle A circle.
    properties
        Radius = 1 % Radius of the circle.
    end
    events
        Changed % The radius changed.
    end
    methods
        function a = area(obj)
            % area Area of the circle.
            a = pi * obj.Radius^2;
        end
    end
end
