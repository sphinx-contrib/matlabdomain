classdef Top < handle
    % TOP The top of the diamond, in a namespace.
    properties
        topProp % TOPPROP A property of Top.
    end
    properties (Access = private)
        topSecret % TOPSECRET A private property of Top.
    end
    methods
        function obj = Top()
            % TOP The constructor of Top.
        end
        function speak(obj)
            % SPEAK Top speaks.
        end
        function walk(obj)
            % WALK Top walks.
        end
    end
    methods (Static)
        function t = create()
            % CREATE A static method of Top.
        end
    end
    events
        Moved % MOVED An event of Top.
    end
end
