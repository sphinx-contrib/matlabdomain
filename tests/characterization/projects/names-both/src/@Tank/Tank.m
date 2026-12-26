classdef Tank
    % TANK A tank with a property and a method of one name.
    %
    % Tank Properties:
    %   level - the level now
    %
    % Tank Methods:
    %   level - the level after some time
    properties
        level = 1 % LEVEL The level now, in metres.
    end
    methods
        function obj = Tank(level)
            % TANK Make a tank.
            obj.level = level;
        end
    end
end
