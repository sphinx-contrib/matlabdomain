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

        %{
        A block comment before a method.
        %}
        function fill(obj, liters)
            % FILL Add LITERS, up to the volume. It has a nested function.
            obj.level = limited(obj.level + liters);

            function v = limited(v)
                v = min(v, obj.Volume);
            end
        end
    end
end

function check(tank)
% A local function after the class.
assert(tank.level <= tank.Volume);
end
