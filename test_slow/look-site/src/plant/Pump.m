classdef Pump
    % PUMP A pump, a class with a namespace of the same name beside it.
    %
    %   Pump is this class; Pump.curve is the function in +Pump/curve.m.
    %
    %   See also Pump.curve

    properties
        Flow (1,1) double = 0  % Flow, in liters a second
    end

    methods
        function obj = start(obj)
            % START Run the pump at its rated flow.
            obj.Flow = 5;
        end
    end
end
