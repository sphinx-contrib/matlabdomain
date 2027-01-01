classdef Tank < handle
    % TANK A tank that holds a liquid.
    %
    %   The class folder @Tank has a property level and a method file
    %   level.m of the same name. MATLAB allows both: the property is
    %   obj.level, the method level(obj).

    properties
        Volume (1,1) double = 10  % Capacity, in liters
        level (1,1) double = 0  % Liters in the tank now
    end

    methods
        function drain(obj)
            % DRAIN Empty the tank.
            obj.level = 0;
        end
    end
end
