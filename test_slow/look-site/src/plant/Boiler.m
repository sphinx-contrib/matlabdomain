classdef Boiler < Tank
    % BOILER A tank that heats its liquid.
    %
    %   It inherits Volume, level, drain, fill and level() from Tank.

    properties
        Pressure (1,1) double = 1  % Pressure, in bar
    end

    methods
        function heat(obj, degrees)
            % HEAT Raise the temperature by DEGREES.
            obj.Pressure = obj.Pressure + degrees / 100;
        end
    end
end
